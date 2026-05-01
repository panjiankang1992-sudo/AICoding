"""
通用 MCP 工具

提供加解密和文件扫描的 MCP 工具接口
支持 stdio 和 streamable-http 两种传输方式
"""
from __future__ import annotations

from typing import Any
from fastmcp import FastMCP

from src.services.encryption.encryption_service import EncryptionService
from src.services.file_scanner.scanner import ScannerService
from src.services.llm_tagger.service import LLMTaggingService
from src.repositories.file_record_repo import FileRecordRepository
from src.core.logger import logger

# 创建 FastMCP 实例
mcp = FastMCP("custom-common-mcp")

# 创建操作实例
_encryption_service = EncryptionService()
_scanner = ScannerService()
_repo = FileRecordRepository()
_llm_tagger = LLMTaggingService()


def get_mcp_app():
    """获取 MCP ASGI 应用（用于 HTTP 托管）"""
    return mcp.http_app


# =============================================================================
# Encryption 工具（从 encryption_mcp.py 合并）
# =============================================================================


@mcp.tool()
def encrypt_text(plaintext: str) -> dict[str, Any]:
    """
    加密明文字符串，返回 Fernet 密文

    Args:
        plaintext: 待加密的明文字符串

    Returns:
        包含加密结果的响应，密文在 data.ciphertext 字段
    """
    try:
        logger.info(f"encrypt_text called: plaintext length={len(plaintext)}")
        ciphertext = _encryption_service.encrypt(plaintext)
        return {
            "success": True,
            "data": {
                "ciphertext": ciphertext,
                "length": len(ciphertext),
            },
        }
    except ValueError as e:
        logger.warning(f"encrypt_text validation error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}
    except Exception as e:
        logger.error(f"encrypt_text error: {str(e)}")
        return {"success": False, "error": f"Encryption failed: {str(e)}", "data": None}


@mcp.tool()
def decrypt_text(ciphertext: str) -> dict[str, Any]:
    """
    解密 Fernet 密文，返回原始明文

    Args:
        ciphertext: 待解密的 Fernet 密文字符串

    Returns:
        包含解密结果的响应，明文在 data.plaintext 字段
    """
    try:
        logger.info(f"decrypt_text called: ciphertext length={len(ciphertext)}")
        plaintext = _encryption_service.decrypt(ciphertext)
        return {
            "success": True,
            "data": {
                "plaintext": plaintext,
            },
        }
    except ValueError as e:
        logger.warning(f"decrypt_text validation error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}
    except Exception as e:
        logger.error(f"decrypt_text error: {str(e)}")
        return {"success": False, "error": f"Decryption failed: {str(e)}", "data": None}


# =============================================================================
# File Scanner 工具（从 file_scanner_mcp.py 合并）
# =============================================================================


@mcp.tool()
def file_scan_trigger(
    scan_dirs: list[str] | None = None, datasource: str = "default"
) -> dict[str, Any]:
    """
    触发文件扫描任务

    Args:
        scan_dirs: 指定扫描目录列表，为空则使用配置文件中的目录
        datasource: MySQL数据源名称，默认"default"

    Returns:
        扫描结果，包含统计信息
    """
    try:
        logger.info(
            f"file_scan_trigger called: scan_dirs={scan_dirs}, datasource={datasource}"
        )
        scanner = (
            ScannerService(datasource=datasource)
            if datasource != "default"
            else _scanner
        )
        result = scanner.scan_directory(scan_dirs=scan_dirs)

        return {
            "success": True,
            "data": {
                "status": result.status,
                "total_scanned": result.total_scanned,
                "new_records": result.new_records,
                "updated_records": result.updated_records,
                "deleted_duplicates": result.deleted_duplicates,
                "skipped_unchanged": result.skipped_unchanged,
                "errors": result.errors,
                "error_details": [
                    {"file_path": e.file_path, "error_message": e.error_message}
                    for e in result.error_details
                ],
                "message": result.message,
            },
        }
    except Exception as e:
        logger.error(f"file_scan_trigger error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def file_scan_list(
    page: int = 1,
    page_size: int = 20,
    keyword: str = "",
    datasource: str = "default",
) -> dict[str, Any]:
    """
    查询文件记录列表

    Args:
        page: 页码，从1开始
        page_size: 每页记录数
        keyword: 文件名关键词筛选
        datasource: MySQL数据源名称

    Returns:
        文件记录列表，包含分页信息
    """
    try:
        logger.info(
            f"file_scan_list called: page={page}, page_size={page_size}, keyword={keyword}"
        )
        repo = (
            FileRecordRepository(datasource=datasource)
            if datasource != "default"
            else _repo
        )
        result = repo.find_by_keyword_paginated(
            keyword=keyword, page=page, page_size=page_size
        )

        return result
    except Exception as e:
        logger.error(f"file_scan_list error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def file_scan_detail(file_id: int, datasource: str = "default") -> dict[str, Any]:
    """
    查询单个文件记录详情

    Args:
        file_id: 文件记录ID
        datasource: MySQL数据源名称

    Returns:
        文件记录详情
    """
    try:
        logger.info(f"file_scan_detail called: file_id={file_id}")
        repo = (
            FileRecordRepository(datasource=datasource)
            if datasource != "default"
            else _repo
        )
        record = repo.find_by_id(file_id=file_id)

        if record is None:
            return {
                "success": False,
                "error": f"FileRecord not found: id={file_id}",
                "data": None,
            }

        return {"success": True, "data": record}
    except Exception as e:
        logger.error(f"file_scan_detail error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


# =============================================================================
# LLM File Tagger 工具
# =============================================================================


@mcp.tool()
def file_tag_single(file_id: int, datasource: str = "default") -> dict[str, Any]:
    """
    为单个文件打标签

    Args:
        file_id: file_record 表中的记录 ID
        datasource: MySQL 数据源名称，默认 "default"

    Returns:
        标签操作结果
    """
    try:
        logger.info(f"file_tag_single called: file_id={file_id}, datasource={datasource}")
        tagger = (
            LLMTaggingService(datasource=datasource)
            if datasource != "default"
            else _llm_tagger
        )
        result = tagger.tag_single_file(file_id)
        return {"success": result.success, "data": result.to_dict(), "error": result.error}
    except Exception as e:
        logger.error(f"file_tag_single error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def file_tag_batch(
    filter_empty: bool = True,
    file_type: str | None = None,
    datasource: str = "default",
) -> dict[str, Any]:
    """
    批量为文件打标签

    Args:
        filter_empty: 是否仅处理 tags 为空的记录
        file_type: 按文件类型筛选（如 "image", "video", "text"）
        datasource: MySQL 数据源名称，默认 "default"

    Returns:
        批量标签结果
    """
    try:
        logger.info(
            f"file_tag_batch called: filter_empty={filter_empty}, file_type={file_type}"
        )
        tagger = (
            LLMTaggingService(datasource=datasource)
            if datasource != "default"
            else _llm_tagger
        )
        result = tagger.tag_batch(filter_empty=filter_empty, file_type=file_type)
        return {"success": True, "data": result.to_dict()}
    except Exception as e:
        logger.error(f"file_tag_batch error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def file_tag_query(file_id: int, datasource: str = "default") -> dict[str, Any]:
    """
    查询文件标签

    Args:
        file_id: 文件记录 ID
        datasource: MySQL 数据源名称，默认 "default"

    Returns:
        标签查询结果
    """
    try:
        logger.info(f"file_tag_query called: file_id={file_id}")
        tagger = (
            LLMTaggingService(datasource=datasource)
            if datasource != "default"
            else _llm_tagger
        )
        result = tagger.query_tag(file_id)
        return {"success": result.success, "data": result.to_dict(), "error": result.error}
    except Exception as e:
        logger.error(f"file_tag_query error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def file_tag_update(
    file_id: int, tags: str, datasource: str = "default"
) -> dict[str, Any]:
    """
    更新文件标签

    Args:
        file_id: 文件记录 ID
        tags: 新标签（逗号分隔）
        datasource: MySQL 数据源名称，默认 "default"

    Returns:
        标签更新结果
    """
    try:
        logger.info(f"file_tag_update called: file_id={file_id}, tags={tags}")
        tagger = (
            LLMTaggingService(datasource=datasource)
            if datasource != "default"
            else _llm_tagger
        )
        result = tagger.update_tag(file_id, tags)
        return {"success": result.success, "data": result.to_dict(), "error": result.error}
    except Exception as e:
        logger.error(f"file_tag_update error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def file_tag_clear(file_id: int, datasource: str = "default") -> dict[str, Any]:
    """
    清除文件标签

    Args:
        file_id: 文件记录 ID
        datasource: MySQL 数据源名称，默认 "default"

    Returns:
        标签清除结果
    """
    try:
        logger.info(f"file_tag_clear called: file_id={file_id}")
        tagger = (
            LLMTaggingService(datasource=datasource)
            if datasource != "default"
            else _llm_tagger
        )
        result = tagger.clear_tag(file_id)
        return {"success": result.success, "data": result.to_dict(), "error": result.error}
    except Exception as e:
        logger.error(f"file_tag_clear error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}