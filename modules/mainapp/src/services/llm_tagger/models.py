"""
LLM 文件标签 - 数据模型

定义 FileType 枚举、TagResult、BatchTagResult、LLMConfig 等数据结构
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FileType(Enum):
    """文件类型枚举"""

    IMAGE = "image"  # 图片类
    VIDEO = "video"  # 视频类
    TEXT = "text"  # 文本类
    FALLBACK = "fallback"  # 兜底类型

    @classmethod
    def from_extension(cls, ext: str) -> "FileType":
        """
        根据文件扩展名判断文件类型

        Args:
            ext: 文件扩展名（不含点，如 "jpg", "txt"）

        Returns:
            FileType 枚举值
        """
        ext_lower = ext.lower()

        # 图片类扩展名
        image_exts = {"jpg", "jpeg", "png", "gif", "webp", "bmp", "tiff", "tif", "ico", "svg"}
        if ext_lower in image_exts:
            return cls.IMAGE

        # 视频类扩展名
        video_exts = {"mp4", "avi", "mkv", "mov", "wmv", "flv", "webm", "m4v", "mpg", "mpeg"}
        if ext_lower in video_exts:
            return cls.VIDEO

        # 文本类扩展名（可读取为纯文本）
        text_exts = {
            "txt", "md", "csv", "log", "json", "xml", "yaml", "yml", "ini", "conf", "cfg",
            "py", "js", "java", "c", "cpp", "h", "hpp", "cs", "go", "rs", "rb", "php",
            "html", "css", "scss", "less", "sh", "bash", "zsh", "bat", "cmd", "ps1",
            "sql", "r", "scala", "swift", "kt", "kts", "gradle", "toml", "env",
        }
        if ext_lower in text_exts:
            return cls.TEXT

        # 其他格式走兜底
        return cls.FALLBACK


@dataclass
class TagResult:
    """单文件标签操作结果"""

    success: bool  # 是否成功
    file_id: int  # 文件记录 ID
    tags: str = ""  # 逗号分隔的标签
    message: str = ""  # 结果描述
    error: str | None = None  # 错误信息（失败时）

    def to_dict(self) -> dict[str, Any]:
        """转换为字典格式"""
        return {
            "success": self.success,
            "file_id": self.file_id,
            "tags": self.tags,
            "message": self.message,
            "error": self.error,
        }


@dataclass
class BatchTagResult:
    """批量标签操作结果"""

    total: int = 0  # 总数
    success: int = 0  # 成功数
    skipped: int = 0  # 跳过数
    failed: int = 0  # 失败数
    skipped_details: list[dict[str, Any]] = field(default_factory=list)  # 跳过详情
    failed_details: list[dict[str, Any]] = field(default_factory=list)  # 失败详情

    def to_dict(self) -> dict[str, Any]:
        """转换为字典格式"""
        return {
            "total": self.total,
            "success": self.success,
            "skipped": self.skipped,
            "failed": self.failed,
            "skipped_details": self.skipped_details,
            "failed_details": self.failed_details,
        }


@dataclass
class LLMConfig:
    """LLM 配置"""

    enabled: bool = True
    provider: str = "openai"  # openai, zhipu, qwen, deepseek
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    timeout: int = 120  # 超时秒数
    max_retries: int = 5  # 最大重试次数
    max_file_size: dict[str, int] = field(
        default_factory=lambda: {
            "image": 10 * 1024 * 1024,  # 10MB
            "text": 2 * 1024 * 1024,  # 2MB
        }
    )
    max_text_length: int = 4000  # 文本内容最大长度

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LLMConfig":
        """从字典创建配置"""
        return cls(
            enabled=data.get("enabled", True),
            provider=data.get("provider", "openai"),
            base_url=data.get("base_url", ""),
            api_key=data.get("api_key", ""),
            model=data.get("model", ""),
            timeout=data.get("timeout", 120),
            max_retries=data.get("max_retries", 5),
            max_file_size=data.get(
                "max_file_size",
                {"image": 10 * 1024 * 1024, "text": 2 * 1024 * 1024},
            ),
            max_text_length=data.get("max_text_length", 4000),
        )


@dataclass
class FileMetadata:
    """文件元信息（用于构建 Prompt）"""

    file_name: str
    file_path: str
    file_size: int
    file_type: FileType

    def build_video_prompt_vars(self) -> dict[str, str]:
        """构建视频类 Prompt 变量"""
        return {
            "file_name": self.file_name,
            "file_size": str(self.file_size),
        }

    def build_fallback_prompt_vars(self) -> dict[str, str]:
        """构建兜底类型 Prompt 变量"""
        return {
            "file_name": self.file_name,
            "file_path": self.file_path,
            "file_size": str(self.file_size),
        }
