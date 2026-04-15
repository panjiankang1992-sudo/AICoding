"""
PikPak MCP 工具

提供 PikPak 云盘操作的 MCP 工具接口
支持 stdio 和 streamable-http 两种传输方式
"""

from typing import List, Dict, Any
from fastmcp import FastMCP

from src.services.pikpak.pikpak_operations import PikPakOperations
from src.services.pikpak.sync_manager import SyncManager
from src.core.logger import logger

# 创建 FastMCP 实例
mcp = FastMCP("PikPak Tools")

# 创建操作实例
_pikpak_ops = PikPakOperations()
_sync_manager = SyncManager()


def get_mcp_app():
    """获取 MCP ASGI 应用（用于 HTTP 托管）"""
    return mcp.http_app


@mcp.tool()
def pikpak_list_files(path: str = "/") -> List[Dict[str, Any]]:
    """
    列出 PikPak 云盘指定路径下的文件/文件夹

    Args:
        path: 云盘路径，如 "/" 或 "/我的文件夹"

    Returns:
        文件列表
    """
    try:
        logger.info(f"pikpak_list_files called: path={path}")
        return _pikpak_ops.list_files(path=path)
    except Exception as e:
        logger.error(f"pikpak_list_files error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def pikpak_get_file_details(path: str) -> Dict[str, Any]:
    """
    获取 PikPak 文件/文件夹详情

    Args:
        path: 云盘路径

    Returns:
        文件详情
    """
    try:
        logger.info(f"pikpak_get_file_details called: path={path}")
        return _pikpak_ops.get_file_details(path=path)
    except Exception as e:
        logger.error(f"pikpak_get_file_details error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def pikpak_move_item(source_path: str, destination_path: str) -> Dict[str, Any]:
    """
    移动 PikPak 文件/文件夹

    Args:
        source_path: 源路径
        destination_path: 目标路径

    Returns:
        操作结果
    """
    try:
        logger.info(f"pikpak_move_item called: {source_path} -> {destination_path}")
        return _pikpak_ops.move_item(
            source_path=source_path, destination_path=destination_path
        )
    except Exception as e:
        logger.error(f"pikpak_move_item error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def pikpak_delete_item(path: str) -> Dict[str, Any]:
    """
    删除 PikPak 文件/文件夹

    Args:
        path: 云盘路径

    Returns:
        操作结果
    """
    try:
        logger.info(f"pikpak_delete_item called: path={path}")
        return _pikpak_ops.delete_item(path=path)
    except Exception as e:
        logger.error(f"pikpak_delete_item error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def pikpak_cloud_download(
    urls: List[str], destination_folder: str = "/downloads"
) -> Dict[str, Any]:
    """
    添加 PikPak 云下载任务

    Args:
        urls: 下载链接列表
        destination_folder: 目标文件夹

    Returns:
        添加结果
    """
    try:
        logger.info(f"pikpak_cloud_download called: {len(urls)} URLs")
        return _pikpak_ops.cloud_download(
            urls=urls, destination_folder=destination_folder
        )
    except Exception as e:
        logger.error(f"pikpak_cloud_download error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def pikpak_sync_to_local(cloud_path: str, local_path: str) -> Dict[str, Any]:
    """
    同步 PikPak 文件夹到本地（异步并发）

    Args:
        cloud_path: 云盘路径
        local_path: 本地路径

    Returns:
        同步结果
    """
    try:
        logger.info(f"pikpak_sync_to_local called: {cloud_path} -> {local_path}")
        import asyncio

        return asyncio.run(
            _sync_manager.sync_to_local(cloud_path=cloud_path, local_path=local_path)
        )
    except Exception as e:
        logger.error(f"pikpak_sync_to_local error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}
