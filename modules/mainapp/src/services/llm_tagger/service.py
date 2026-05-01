"""
LLM 文件标签服务

核心服务类：LLMTaggingService
负责文件类型检测、Prompt 选择、LLM 调用、响应解析、标签更新
"""
from __future__ import annotations

import base64
import json
import os
import re
import time
from pathlib import Path
from typing import Any

import yaml
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import Config
from src.core.logger import logger
from src.repositories.file_record_repo import FileRecordRepository
from src.services.encryption.encryption_service import EncryptionService
from src.services.llm_tagger.models import (
    BatchTagResult,
    FileMetadata,
    FileType,
    LLMConfig,
    TagResult,
)


class LLMTaggingService:
    """
    LLM 文件标签服务

    核心功能：
    - 单文件标签（tag_single_file）
    - 批量标签（tag_batch）
    - 查询/更新/清除标签
    """

    # 类级别重试配置（从配置读取）
    _config: LLMConfig | None = None
    _prompts: dict[str, str | None] = None

    def __init__(self, datasource: str = "default", database: str | None = None):
        """
        初始化 LLM 标签服务

        Args:
            datasource: MySQL 数据源名称
            database: 数据库名称
        """
        self._datasource = datasource
        self._database = database
        self._repo = FileRecordRepository(datasource=datasource, database=database)
        self._encryption_service = EncryptionService()

        # 延迟加载配置
        self._ensure_config_loaded()

    def _ensure_config_loaded(self) -> None:
        """确保配置已加载"""
        if LLMTaggingService._config is None:
            config_data = Config.get("llm_tagger", {})
            LLMTaggingService._config = LLMConfig.from_dict(config_data)

            # 加载提示词模板
            prompts_path = Path(__file__).parent / "prompts.yaml"
            if prompts_path.exists():
                with open(prompts_path, "r", encoding="utf-8") as f:
                    prompts_data = yaml.safe_load(f)
                    LLMTaggingService._prompts = prompts_data.get("prompts", {})

    @property
    def config(self) -> LLMConfig:
        """获取 LLM 配置"""
        self._ensure_config_loaded()
        return LLMTaggingService._config

    @property
    def prompts(self) -> dict[str, str]:
        """获取提示词模板"""
        self._ensure_config_loaded()
        return LLMTaggingService._prompts or {}

    def _detect_file_type(self, file_path: str) -> FileType:
        """
        根据文件扩展名检测文件类型

        Args:
            file_path: 文件完整路径

        Returns:
            FileType 枚举值
        """
        ext = Path(file_path).suffix.lstrip(".")
        return FileType.from_extension(ext)

    def _load_prompt(self, file_type: FileType) -> str:
        """
        根据文件类型加载对应的提示词模板

        Args:
            file_type: 文件类型

        Returns:
            提示词模板字符串
        """
        prompt_key = file_type.value
        return self.prompts.get(prompt_key, self.prompts.get("fallback", ""))

    def _read_text_file(self, file_path: str, max_length: int) -> str:
        """
        读取文本文件内容

        Args:
            file_path: 文件完整路径
            max_length: 最大读取长度

        Returns:
            文件内容（可能被截断）
        """
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read(max_length)
                return content
        except Exception as e:
            logger.warning(f"读取文本文件失败: {file_path}, {e}")
            return ""

    def _prepare_image_base64(self, file_path: str) -> str | None:
        """
        将图片文件编码为 base64

        Args:
            file_path: 图片文件完整路径

        Returns:
            base64 编码字符串（带 data URI 前缀），失败返回 None
        """
        try:
            with open(file_path, "rb") as f:
                image_data = f.read()
                b64 = base64.b64encode(image_data).decode("utf-8")
                # 简单判断图片类型
                ext = Path(file_path).suffix.lower().lstrip(".")
                mime_types = {
                    "jpg": "image/jpeg",
                    "jpeg": "image/jpeg",
                    "png": "image/png",
                    "gif": "image/gif",
                    "webp": "image/webp",
                    "bmp": "image/bmp",
                    "tiff": "image/tiff",
                    "tif": "image/tiff",
                }
                mime = mime_types.get(ext, "image/jpeg")
                return f"data:{mime};base64,{b64}"
        except Exception as e:
            logger.warning(f"读取图片文件失败: {file_path}, {e}")
            return None

    def _call_llm(
        self,
        prompt: str,
        image_base64: str | None = None,
        text_content: str | None = None,
    ) -> str:
        """
        调用 LLM API

        Args:
            prompt: 提示词
            image_base64: 图片 base64（图片类型文件）
            text_content: 文本内容（文本类型文件）

        Returns:
            LLM 原始响应文本
        """
        # 获取解密后的 API Key
        api_key = self._get_api_key()
        if not api_key:
            raise ValueError("LLM API Key 未配置")

        # 构建消息
        messages = [{"role": "user", "content": []}]

        # 构建内容
        if image_base64:
            # 多模态图片消息
            content_parts = [{"type": "text", "text": prompt}]
            # 提取纯 base64（去掉 data URI 前缀）
            pure_b64 = image_base64.split(",", 1)[1] if "," in image_base64 else image_base64
            content_parts.insert(
                0,
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{pure_b64}"},
                },
            )
            messages[0]["content"] = content_parts
        elif text_content:
            # 文本消息
            filled_prompt = prompt.replace("{text_content}", text_content)
            messages[0]["content"] = filled_prompt
        else:
            # 兜底类型（视频/未知）
            messages[0]["content"] = prompt

        # 创建 OpenAI 客户端
        client = OpenAI(api_key=api_key, base_url=self.config.base_url or None)

        # 调用 API（带重试）
        response = self._call_with_retry(client, messages)
        return response

    def _call_with_retry(self, client: OpenAI, messages: list[dict[str, str | list[str]]]) -> str:
        """
        带重试的 LLM 调用

        Args:
            client: OpenAI 客户端
            messages: 消息列表

        Returns:
            LLM 响应文本
        """
        max_attempts = self.config.max_retries
        last_error = None

        for attempt in range(1, max_attempts + 1):
            try:
                response = client.chat.completions.create(  # type: ignore[arg-type]
                    model=self.config.model,
                    messages=messages,
                    response_format={"type": "json_object"},
                    timeout=self.config.timeout,
                )
                content = response.choices[0].message.content or ""
                # 移除 MiniMax 思考标签
                content = re.sub(r'<think>[\s\S]*?</think>', '', content).strip()
                return content
            except Exception as e:
                last_error = e
                logger.warning(f"LLM API 调用失败（第 {attempt}/{max_attempts} 次）: {e}")
                if attempt < max_attempts:
                    wait_time = min(2**attempt, 60)  # 指数退避，最大 60 秒
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)

        raise last_error or ValueError("LLM API 调用失败")

    def _parse_response(self, raw_response: str) -> list[str]:
        """
        解析 LLM 响应，提取标签数组

        Args:
            raw_response: LLM 原始响应

        Returns:
            标签列表
        """
        try:
            # 尝试解析为 JSON
            data = json.loads(raw_response)

            # 尝试从不同格式提取标签
            # 格式 1: {"tags": ["a", "b"]}
            if isinstance(data, dict):
                for key in ["tags", "labels", "keywords", "result"]:
                    if key in data and isinstance(data[key], list):
                        return [str(item) for item in data[key] if item]
                # 如果直接返回数组
                if isinstance(data.get("data"), list):
                    return [str(item) for item in data["data"] if item]
            elif isinstance(data, list):
                return [str(item) for item in data if item]

            logger.warning(f"无法从响应中提取标签数组: {raw_response}")
            return []
        except json.JSONDecodeError as e:
            logger.warning(f"JSON 解析失败: {e}, 原始响应: {raw_response[:200]}")
            return []

    def _get_api_key(self) -> str:
        """
        获取解密后的 API Key

        Returns:
            解密后的 API Key
        """
        encrypted_key = self.config.api_key
        if not encrypted_key:
            return ""

        # 如果是加密格式（gAAAAAB 开头），则解密
        if encrypted_key.startswith("gAAAAAB"):
            try:
                return self._encryption_service.decrypt(encrypted_key)
            except Exception as e:
                logger.error(f"API Key 解密失败: {e}")
                return ""
        else:
            # 明文直接返回
            return encrypted_key

    def _check_file_size(self, file_path: str, file_type: FileType) -> tuple[bool, str]:
        """
        检查文件大小是否超过阈值

        Args:
            file_path: 文件路径
            file_type: 文件类型

        Returns:
            (是否通过, 原因信息)
        """
        try:
            file_size = os.path.getsize(file_path)
        except Exception:
            return True, ""  # 无法获取大小时默认通过

        max_sizes = self.config.max_file_size
        if file_type == FileType.IMAGE:
            max_size = max_sizes.get("image", 10 * 1024 * 1024)
            if file_size > max_size:
                return False, f"图片文件过大（{file_size} > {max_size}字节）"
        elif file_type == FileType.TEXT:
            max_size = max_sizes.get("text", 2 * 1024 * 1024)
            if file_size > max_size:
                return False, f"文本文件过大（{file_size} > {max_size}字节）"

        return True, ""

    def _tag_file_by_id(self, file_record: dict[str, Any]) -> TagResult:
        """
        为单个文件打标签（内部方法）

        Args:
            file_record: 文件记录字典

        Returns:
            TagResult
        """
        file_id = file_record["id"]
        file_path = file_record["file_path"]
        file_name = file_record["file_name"]
        file_size = file_record["file_size"]

        try:
            # 检测文件类型
            file_type = self._detect_file_type(file_path)
            logger.info(f"文件类型检测: {file_path} -> {file_type.value}")

            # 检查文件大小
            size_ok, skip_reason = self._check_file_size(file_path, file_type)
            if not size_ok:
                logger.info(f"文件跳过（大小检查）: {file_path}, {skip_reason}")
                return TagResult(
                    success=True,
                    file_id=file_id,
                    tags="",
                    message=f"跳过: {skip_reason}",
                )

            # 加载对应类型的 Prompt
            prompt_template = self._load_prompt(file_type)

            # 根据类型准备 LLM 调用参数
            image_base64 = None
            text_content = None

            if file_type == FileType.IMAGE:
                image_base64 = self._prepare_image_base64(file_path)
                if image_base64 is None:
                    return TagResult(
                        success=False,
                        file_id=file_id,
                        error=f"无法读取图片文件: {file_path}",
                    )
            elif file_type == FileType.TEXT:
                text_content = self._read_text_file(
                    file_path, self.config.max_text_length
                )
                if not text_content:
                    return TagResult(
                        success=False,
                        file_id=file_id,
                        error=f"无法读取文本文件: {file_path}",
                    )
            elif file_type == FileType.VIDEO:
                # 视频类：填充 Prompt 变量
                metadata = FileMetadata(
                    file_name=file_name,
                    file_path=file_path,
                    file_size=file_size,
                    file_type=file_type,
                )
                vars_dict = metadata.build_video_prompt_vars()
                prompt_template = prompt_template.format(**vars_dict)
            else:
                # 兜底类型：填充 Prompt 变量
                metadata = FileMetadata(
                    file_name=file_name,
                    file_path=file_path,
                    file_size=file_size,
                    file_type=file_type,
                )
                vars_dict = metadata.build_fallback_prompt_vars()
                prompt_template = prompt_template.format(**vars_dict)

            # 调用 LLM
            logger.info(f"开始调用 LLM: file_id={file_id}, type={file_type.value}")
            raw_response = self._call_llm(
                prompt=prompt_template,
                image_base64=image_base64,
                text_content=text_content,
            )

            # 解析响应
            tags_list = self._parse_response(raw_response)
            if not tags_list:
                return TagResult(
                    success=False,
                    file_id=file_id,
                    error="LLM 返回为空或格式无效",
                )

            # 转换为逗号分隔字符串
            tags_str = ",".join(tags_list)
            logger.info(f"标签生成成功: file_id={file_id}, tags={tags_str}")

            # 更新数据库
            update_result = self._repo.update_tags(file_id, tags_str)
            if not update_result.get("success"):
                return TagResult(
                    success=False,
                    file_id=file_id,
                    error=f"更新数据库失败: {update_result.get('error')}",
                )

            return TagResult(
                success=True,
                file_id=file_id,
                tags=tags_str,
                message="标签更新成功",
            )

        except Exception as e:
            logger.error(f"打标签失败: file_id={file_id}, error={e}")
            return TagResult(success=False, file_id=file_id, error=str(e))

    def tag_single_file(self, file_id: int) -> TagResult:
        """
        为单个文件打标签

        Args:
            file_id: file_record 表中的记录 ID

        Returns:
            TagResult
        """
        logger.info(f"单文件标签请求: file_id={file_id}")

        # 查询文件记录
        file_record = self._repo.find_by_id(file_id)
        if not file_record:
            logger.warning(f"文件记录不存在: file_id={file_id}")
            return TagResult(
                success=False,
                file_id=file_id,
                error=f"文件记录不存在: id={file_id}",
            )

        return self._tag_file_by_id(file_record)

    def tag_batch(
        self,
        filter_empty: bool = True,
        file_type: str | None = None,
    ) -> BatchTagResult:
        """
        批量为文件打标签

        Args:
            filter_empty: 是否仅处理 tags 为空的记录
            file_type: 按文件类型筛选（如 "image", "video", "text"）

        Returns:
            BatchTagResult
        """
        logger.info(f"批量标签请求: filter_empty={filter_empty}, file_type={file_type}")

        result = BatchTagResult()

        # 构建筛选条件
        conditions = []
        params = []

        if filter_empty:
            conditions.append("(tags = '' OR tags IS NULL)")

        if file_type:
            # 需要根据扩展名筛选（简化处理：只支持一种 file_type 值）
            # 实际实现中需要更复杂的扩展名映射
            conditions.append("file_name LIKE '%%.%s'" % file_type)

        where_clause = " AND ".join(conditions) if conditions else "1=1"

        # 分页获取待处理记录
        page = 1
        page_size = 50
        max_pages = 100  # 最多处理 100 页，避免无限循环

        while page <= max_pages:
            offset = (page - 1) * page_size
            sql = f"SELECT * FROM file_record WHERE {where_clause} LIMIT %s OFFSET %s"
            query_params = params + [page_size, offset]

            try:
                query_result = self._repo._mysql_ops.execute_query_safe(
                    query=sql,
                    params=tuple(query_params),
                    datasource=self._datasource,
                    limit=page_size,
                )

                if not query_result.get("success"):
                    break

                rows = query_result.get("data", {}).get("rows", [])
                if not rows:
                    break

                for row in rows:
                    result.total += 1
                    tag_result = self._tag_file_by_id(row)

                    if tag_result.success:
                        if tag_result.message and "跳过" in tag_result.message:
                            result.skipped += 1
                            result.skipped_details.append(
                                {"file_id": row["id"], "reason": tag_result.message}
                            )
                        else:
                            result.success += 1
                    else:
                        result.failed += 1
                        result.failed_details.append(
                            {"file_id": row["id"], "error": tag_result.error}
                        )

                page += 1

            except Exception as e:
                logger.error(f"批量处理出错: {e}")
                break

        logger.info(
            f"批量标签完成: total={result.total}, success={result.success}, "
            f"skipped={result.skipped}, failed={result.failed}"
        )

        return result

    def query_tag(self, file_id: int) -> TagResult:
        """
        查询文件标签

        Args:
            file_id: 文件记录 ID

        Returns:
            TagResult
        """
        file_record = self._repo.find_by_id(file_id)
        if not file_record:
            return TagResult(
                success=False,
                file_id=file_id,
                error=f"文件记录不存在: id={file_id}",
            )

        tags = file_record.get("tags", "")
        return TagResult(success=True, file_id=file_id, tags=tags, message="查询成功")

    def update_tag(self, file_id: int, tags: str) -> TagResult:
        """
        更新文件标签

        Args:
            file_id: 文件记录 ID
            tags: 新标签（逗号分隔）

        Returns:
            TagResult
        """
        file_record = self._repo.find_by_id(file_id)
        if not file_record:
            return TagResult(
                success=False,
                file_id=file_id,
                error=f"文件记录不存在: id={file_id}",
            )

        update_result = self._repo.update_tags(file_id, tags)
        if not update_result.get("success"):
            return TagResult(
                success=False,
                file_id=file_id,
                error=f"更新失败: {update_result.get('error')}",
            )

        return TagResult(
            success=True, file_id=file_id, tags=tags, message="更新成功"
        )

    def clear_tag(self, file_id: int) -> TagResult:
        """
        清除文件标签

        Args:
            file_id: 文件记录 ID

        Returns:
            TagResult
        """
        return self.update_tag(file_id, "")
