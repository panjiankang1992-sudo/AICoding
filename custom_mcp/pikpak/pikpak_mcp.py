from typing import List, Dict, Any

from custom_mcp.pikpak import PikPakOperations, FileSyncManager
from custom_mcp import logger
from fastmcp import FastMCP

mcp = FastMCP(name="PikPak MCP", version="1.0.0")


@mcp.tool()
def pikpak_list_files(path: str = "/") -> Dict[str, Any]:
    """
    PikPak: 列出云盘指定目录中的文件和文件夹列表

    Args:
        path: 云盘路径，默认为根目录 "/" （例如："/电影" 或 "/下载/2026"）

    Returns:
        包含文件列表的 JSON 数据
    """
    pikpak_ops = PikPakOperations()

    try:
        logger.info(f"Listing files in path: {path}")
        files: List[Dict] = pikpak_ops.list_files(path)

        logger.info(f"Found {len(files)} items in path: {path}")

        return {
            "success": True,
            "files": files,
            "message": f"成功列出 {len(files)} 个项目，路径：{path}"
        }

    except Exception as e:
        logger.error(f"Error listing files in path {path}: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "message": f"列出路径 {path} 失败"
        }


@mcp.tool()
def pikpak_get_file_details(path: str) -> Dict[str, Any]:
    """
    PikPak: 获取指定文件或文件夹的详细信息

    Args:
        path: 云盘中的完整路径（不能为空）

    Returns:
        文件/文件夹详情的 JSON 数据
    """
    if not path or not path.strip():
        return {"success": False, "error": "路径不能为空", "message": "路径不能为空"}

    pikpak_ops = PikPakOperations()

    try:
        logger.info(f"Getting details for path: {path}")
        details = pikpak_ops.get_file_details(path)

        return {
            "success": True,
            "details": details,
            "message": f"成功获取 {path} 的详情"
        }

    except Exception as e:
        logger.error(f"Error getting details for path {path}: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "message": f"获取 {path} 详情失败"
        }


@mcp.tool()
def pikpak_delete_item(path: str) -> Dict[str, Any]:
    """
    PikPak: 删除云盘中的文件或文件夹

    Args:
        path: 要删除的文件或文件夹路径

    Returns:
        删除操作结果
    """
    if not path or not path.strip():
        return {"success": False, "error": "路径不能为空", "message": "路径不能为空"}

    pikpak_ops = PikPakOperations()

    try:
        logger.info(f"Deleting item at path: {path}")
        result = pikpak_ops.delete_item(path)
        return result

    except Exception as e:
        logger.error(f"Error deleting item at path {path}: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "message": f"删除 {path} 失败"
        }


@mcp.tool()
def pikpak_move_item(source_path: str, destination_path: str) -> Dict[str, Any]:
    """
    PikPak: 移动云盘中的文件或文件夹

    Args:
        source_path: 源路径
        destination_path: 目标路径

    Returns:
        移动操作结果
    """
    if not source_path or not source_path.strip():
        return {"success": False, "error": "源路径不能为空", "message": "源路径不能为空"}
    if not destination_path or not destination_path.strip():
        return {"success": False, "error": "目标路径不能为空", "message": "目标路径不能为空"}

    pikpak_ops = PikPakOperations()

    try:
        logger.info(f"Moving item from {source_path} to {destination_path}")
        result = pikpak_ops.move_item(source_path, destination_path)
        return result

    except Exception as e:
        logger.error(f"Error moving item from {source_path} to {destination_path}: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "message": f"从 {source_path} 移动到 {destination_path} 失败"
        }


@mcp.tool()
def pikpak_cloud_download(urls: List[str], destination_folder: str = None) -> Dict[str, Any]:
    """
    PikPak: 使用云下载能力下载链接内容

    Args:
        urls: 要下载的 URL 列表（至少一个）
        destination_folder: 下载到的目标文件夹（可选，默认为默认位置）

    Returns:
        下载任务发起结果
    """
    if not urls or len(urls) == 0:
        return {"success": False, "error": "URL列表不能为空", "message": "URL列表不能为空"}

    pikpak_ops = PikPakOperations()

    try:
        logger.info(f"Initiating cloud download for {len(urls)} URLs to folder: {destination_folder or 'default'}")
        result = pikpak_ops.cloud_download(urls, destination_folder)
        return result

    except Exception as e:
        logger.error(f"Error initiating cloud download: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "message": "发起云下载失败"
        }


@mcp.tool()
def pikpak_sync_to_local(cloud_path: str, local_path: str) -> Dict[str, Any]:
    """
    PikPak: 将云盘内容异步同步到本地

    Args:
        cloud_path: 云盘中的源路径
        local_path: 本地目标文件夹路径

    Returns:
        同步任务结果
    """
    if not cloud_path or not cloud_path.strip():
        return {"success": False, "error": "云盘路径不能为空", "message": "云盘路径不能为空"}
    if not local_path or not local_path.strip():
        return {"success": False, "error": "本地路径不能为空", "message": "本地路径不能为空"}

    sync_manager = FileSyncManager()

    try:
        logger.info(f"Initiating sync from cloud {cloud_path} to local {local_path}")
        result = sync_manager.sync_to_local(cloud_path, local_path)
        return result

    except Exception as e:
        logger.error(f"Error initiating sync from {cloud_path} to {local_path}: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "message": f"从 {cloud_path} 同步到 {local_path} 失败"
        }


if __name__ == '__main__':
    mcp.run(transport="stdio")
