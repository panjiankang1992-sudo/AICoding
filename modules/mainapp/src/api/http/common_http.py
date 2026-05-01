"""
通用 HTTP API

提供加解密和文件扫描的 HTTP REST 接口
导出两个子应用：encryption_app（挂载到 /api/encryption）和 file_scanner_app（挂载到 /api/file-scanner）
"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from src.services.encryption.encryption_service import EncryptionService
from src.services.file_scanner.scanner import ScannerService
from src.services.llm_tagger.service import LLMTaggingService
from src.repositories.file_record_repo import FileRecordRepository
from src.core.logger import logger

# 创建操作实例
_encryption_service = EncryptionService()
_scanner = ScannerService()
_repo = FileRecordRepository()
_llm_tagger = LLMTaggingService()


# =============================================================================
# Encryption 子应用（挂载到 /api/encryption）
# =============================================================================

encryption_app = FastAPI(
    title="Encryption API", version="1.0.0", description="加解密操作 HTTP 接口"
)


class EncryptRequest(BaseModel):
    """加密请求"""

    plaintext: str


class DecryptRequest(BaseModel):
    """解密请求"""

    ciphertext: str


@encryption_app.post("/encrypt")
def encrypt(request: EncryptRequest) -> dict[str, Any]:
    """
    加密明文字符串

    Args:
        request: 包含待加密明文的请求体

    Returns:
        包含密文的响应
    """
    try:
        logger.info(f"POST /encrypt: plaintext length={len(request.plaintext)}")
        ciphertext = _encryption_service.encrypt(request.plaintext)
        return {
            "success": True,
            "data": {
                "ciphertext": ciphertext,
                "length": len(ciphertext),
            },
        }
    except ValueError as e:
        logger.warning(f"encrypt validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"encrypt error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Encryption failed: {str(e)}")


@encryption_app.post("/decrypt")
def decrypt(request: DecryptRequest) -> dict[str, Any]:
    """
    解密 Fernet 密文

    Args:
        request: 包含待解密密文的请求体

    Returns:
        包含明文的响应
    """
    try:
        logger.info(f"POST /decrypt: ciphertext length={len(request.ciphertext)}")
        plaintext = _encryption_service.decrypt(request.ciphertext)
        return {
            "success": True,
            "data": {
                "plaintext": plaintext,
            },
        }
    except ValueError as e:
        logger.warning(f"decrypt validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"decrypt error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Decryption failed: {str(e)}")


@encryption_app.get("/health")
def encryption_health_check() -> dict[str, str]:
    """加密服务健康检查"""
    configured = _encryption_service.is_configured()
    return {
        "status": "healthy" if configured else "degraded",
        "service": "encryption-api",
        "encryption_configured": str(configured),
    }


# =============================================================================
# File Scanner 子应用（挂载到 /api/file-scanner）
# =============================================================================

file_scanner_app = FastAPI(
    title="File Scanner API", version="1.0.0", description="文件扫描记录 HTTP 接口"
)


class ScanRequest(BaseModel):
    """扫描请求"""

    scan_dirs: list[str] | None = None
    datasource: str = "default"


@file_scanner_app.post("/scan")
def trigger_scan(request: ScanRequest) -> dict[str, Any]:
    """
    触发文件扫描任务

    可指定扫描目录列表，为空则使用配置文件中的目录。
    """
    try:
        logger.info(f"POST /scan: scan_dirs={request.scan_dirs}")
        scanner = (
            ScannerService(datasource=request.datasource)
            if request.datasource != "default"
            else _scanner
        )
        result = scanner.scan_directory(scan_dirs=request.scan_dirs)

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
        logger.error(f"trigger_scan error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_scanner_app.get("/records")
def list_records(
    page: int = Query(1, description="页码"),
    page_size: int = Query(20, description="每页记录数", le=100),
    keyword: str = Query("", description="文件名关键词筛选"),
    datasource: str = Query("default", description="MySQL数据源"),
) -> dict[str, Any]:
    """
    查询文件记录列表（分页）

    支持按文件名关键词筛选。
    """
    try:
        logger.info(
            f"GET /records: page={page}, page_size={page_size}, keyword={keyword}"
        )
        repo = (
            FileRecordRepository(datasource=datasource)
            if datasource != "default"
            else _repo
        )
        return repo.find_by_keyword_paginated(
            keyword=keyword, page=page, page_size=page_size
        )
    except Exception as e:
        logger.error(f"list_records error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_scanner_app.get("/records/{file_id}")
def get_record_detail(
    file_id: int,
    datasource: str = Query("default", description="MySQL数据源"),
) -> dict[str, Any]:
    """
    查询文件记录详情
    """
    try:
        logger.info(f"GET /records/{file_id}")
        repo = (
            FileRecordRepository(datasource=datasource)
            if datasource != "default"
            else _repo
        )
        record = repo.find_by_id(file_id=file_id)

        if record is None:
            raise HTTPException(
                status_code=404, detail=f"FileRecord not found: id={file_id}"
            )

        return {"success": True, "data": record}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"get_record_detail error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_scanner_app.get("/health")
def file_scanner_health_check() -> dict[str, str]:
    """文件扫描服务健康检查"""
    return {"status": "healthy", "service": "file-scanner-api"}


# =============================================================================
# File Tagger 子应用（挂载到 /api/file-tagger）
# =============================================================================

file_tagger_app = FastAPI(
    title="File Tagger API", version="1.0.0", description="LLM 文件标签 HTTP 接口"
)


class TagRequest(BaseModel):
    """单文件标签请求"""

    file_id: int
    datasource: str = "default"


class BatchTagRequest(BaseModel):
    """批量标签请求"""

    filter_empty: bool = True
    file_type: str | None = None
    datasource: str = "default"


class UpdateTagRequest(BaseModel):
    """更新标签请求"""

    file_id: int
    tags: str
    datasource: str = "default"


class ClearTagRequest(BaseModel):
    """清除标签请求"""

    file_id: int
    datasource: str = "default"


@file_tagger_app.post("/tag")
def tag_single(request: TagRequest) -> dict[str, Any]:
    """
    为单个文件打标签

    根据文件类型自动选择对应的 Prompt，调用 LLM 生成标签。
    """
    try:
        logger.info(f"POST /tag: file_id={request.file_id}")
        tagger = (
            LLMTaggingService(datasource=request.datasource)
            if request.datasource != "default"
            else _llm_tagger
        )
        result = tagger.tag_single_file(request.file_id)
        if result.success:
            return {"success": True, "data": result.to_dict()}
        else:
            raise HTTPException(status_code=400, detail=result.error or result.message)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"tag_single error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_tagger_app.post("/batch")
def tag_batch(request: BatchTagRequest) -> dict[str, Any]:
    """
    批量为文件打标签

    按类型分组顺序处理，跳过文件过大的文件，单个失败不影响整体。
    """
    try:
        logger.info(
            f"POST /batch: filter_empty={request.filter_empty}, file_type={request.file_type}"
        )
        tagger = (
            LLMTaggingService(datasource=request.datasource)
            if request.datasource != "default"
            else _llm_tagger
        )
        result = tagger.tag_batch(
            filter_empty=request.filter_empty, file_type=request.file_type
        )
        return {"success": True, "data": result.to_dict()}
    except Exception as e:
        logger.error(f"tag_batch error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_tagger_app.get("/query")
def query_tag(
    file_id: int, datasource: str = Query("default", description="MySQL数据源")
) -> dict[str, Any]:
    """
    查询文件标签
    """
    try:
        logger.info(f"GET /query: file_id={file_id}")
        tagger = (
            LLMTaggingService(datasource=datasource)
            if datasource != "default"
            else _llm_tagger
        )
        result = tagger.query_tag(file_id)
        if result.success:
            return {"success": True, "data": result.to_dict()}
        else:
            raise HTTPException(status_code=404, detail=result.error)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"query_tag error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_tagger_app.post("/update")
def update_tag(request: UpdateTagRequest) -> dict[str, Any]:
    """
    更新文件标签
    """
    try:
        logger.info(f"POST /update: file_id={request.file_id}, tags={request.tags}")
        tagger = (
            LLMTaggingService(datasource=request.datasource)
            if request.datasource != "default"
            else _llm_tagger
        )
        result = tagger.update_tag(request.file_id, request.tags)
        if result.success:
            return {"success": True, "data": result.to_dict()}
        else:
            raise HTTPException(status_code=400, detail=result.error)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"update_tag error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_tagger_app.post("/clear")
def clear_tag(request: ClearTagRequest) -> dict[str, Any]:
    """
    清除文件标签
    """
    try:
        logger.info(f"POST /clear: file_id={request.file_id}")
        tagger = (
            LLMTaggingService(datasource=request.datasource)
            if request.datasource != "default"
            else _llm_tagger
        )
        result = tagger.clear_tag(request.file_id)
        if result.success:
            return {"success": True, "data": result.to_dict()}
        else:
            raise HTTPException(status_code=400, detail=result.error)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"clear_tag error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@file_tagger_app.get("/health")
def file_tagger_health_check() -> dict[str, str]:
    """文件标签服务健康检查"""
    return {"status": "healthy", "service": "file-tagger-api"}