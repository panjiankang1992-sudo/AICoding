"""
PikPak HTTP API

提供 PikPak 云盘操作的 HTTP REST 接口
"""

from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from src.services.pikpak.pikpak_operations import PikPakOperations
from src.services.pikpak.sync_manager import SyncManager
from src.core.logger import logger

# 创建 FastAPI 应用
app = FastAPI(
    title="PikPak API", version="1.0.0", description="PikPak 云盘操作 HTTP 接口"
)

# 创建操作实例
_pikpak_ops = PikPakOperations()
_sync_manager = SyncManager()


# 请求/响应模型
class MoveRequest(BaseModel):
    """移动请求"""

    source_path: str
    destination_path: str


class DeleteRequest(BaseModel):
    """删除请求"""

    path: str


class CloudDownloadRequest(BaseModel):
    """云下载请求"""

    urls: List[str]
    destination_folder: str = "/downloads"


class SyncToLocalRequest(BaseModel):
    """同步到本地请求"""

    cloud_path: str
    local_path: str


@app.get("/api/pikpak/files")
def list_files(path: str = Query("/", description="云盘路径")) -> List[Dict[str, Any]]:
    """
    列出云盘指定路径下的文件/文件夹
    """
    try:
        logger.info(f"GET /api/pikpak/files: path={path}")
        return _pikpak_ops.list_files(path=path)
    except Exception as e:
        logger.error(f"list_files error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/pikpak/files/{path:path}")
def get_file_details(path: str) -> Dict[str, Any]:
    """
    获取文件/文件夹详情
    """
    try:
        logger.info(f"GET /api/pikpak/files/{path}")
        return _pikpak_ops.get_file_details(path=path)
    except Exception as e:
        logger.error(f"get_file_details error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pikpak/move")
def move_item(request: MoveRequest) -> Dict[str, Any]:
    """
    移动文件/文件夹
    """
    try:
        logger.info(
            f"POST /api/pikpak/move: {request.source_path} -> {request.destination_path}"
        )
        return _pikpak_ops.move_item(
            source_path=request.source_path, destination_path=request.destination_path
        )
    except Exception as e:
        logger.error(f"move_item error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pikpak/delete")
def delete_item(request: DeleteRequest) -> Dict[str, Any]:
    """
    删除文件/文件夹
    """
    try:
        logger.info(f"POST /api/pikpak/delete: {request.path}")
        return _pikpak_ops.delete_item(path=request.path)
    except Exception as e:
        logger.error(f"delete_item error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pikpak/cloud-download")
def cloud_download(request: CloudDownloadRequest) -> Dict[str, Any]:
    """
    添加云下载任务
    """
    try:
        logger.info(f"POST /api/pikpak/cloud-download: {len(request.urls)} URLs")
        return _pikpak_ops.cloud_download(
            urls=request.urls, destination_folder=request.destination_folder
        )
    except Exception as e:
        logger.error(f"cloud_download error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pikpak/sync-to-local")
def sync_to_local(request: SyncToLocalRequest) -> Dict[str, Any]:
    """
    同步文件夹到本地（异步并发）
    """
    try:
        logger.info(
            f"POST /api/pikpak/sync-to-local: {request.cloud_path} -> {request.local_path}"
        )
        import asyncio

        return asyncio.run(
            _sync_manager.sync_to_local(
                cloud_path=request.cloud_path, local_path=request.local_path
            )
        )
    except Exception as e:
        logger.error(f"sync_to_local error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check() -> Dict[str, str]:
    """健康检查"""
    return {"status": "healthy", "service": "pikpak-api"}
