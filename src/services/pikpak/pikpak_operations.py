"""
PikPak Operations

提供 PikPak 云盘操作类，支持文件列表、详情、移动、删除、云下载等
"""

import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from src.core.config import Config
from src.core.logger import logger
from src.services.pikpak.rclone_adapter import RCloneAdapter
from src.services.pikpak.exceptions import (
    PikPakError,
    InvalidPathError,
    FileNotFoundError,
)


@dataclass
class FileInfo:
    """文件信息"""

    id: str
    name: str
    path: str
    size: int
    type: str  # "file" / "folder"
    modified_time: str
    mime_type: str


@dataclass
class SyncResult:
    """同步结果"""

    success: bool
    message: str
    type: str  # "single_file" / "folder"
    local_path: str
    task_id: str
    total_files: int = 0
    success_files: int = 0


class PikPakOperations:
    """
    PikPak 云盘操作类

    提供云盘的各种操作功能
    """

    def __init__(self):
        """初始化 PikPak 操作类"""
        self.retry_attempts = Config.get("pikpak.max_retries", 3)
        self.default_download_dir = Config.get("pikpak.default_cloud_dir", "/downloads")
        self.backup_directory = Config.get("pikpak.backup_dir", "/backup")

        # 适配器
        self.rclone_adapter = RCloneAdapter()

    def _execute_with_retry(self, func, *args, **kwargs) -> Any:
        """
        带重试机制的函数执行（指数退避重试）

        Args:
            func: 要执行的函数
            *args: 函数参数
            **kwargs: 函数关键字参数

        Returns:
            函数执行结果
        """
        last_exception = None

        for attempt in range(self.retry_attempts):
            try:
                logger.info(
                    f"Attempt {attempt + 1} of {self.retry_attempts} for {func.__name__}"
                )
                result = func(*args, **kwargs)
                logger.info(
                    f"Successfully completed {func.__name__} on attempt {attempt + 1}"
                )
                return result
            except (PikPakError,) as e:
                last_exception = e
                # 仅对临时性错误进行重试
                if "timeout" in str(e).lower() or "network" in str(e).lower():
                    logger.warning(
                        f"Attempt {attempt + 1} failed for {func.__name__}: {str(e)}"
                    )
                    if attempt < self.retry_attempts - 1:
                        wait_time = min(2**attempt, 30)
                        time.sleep(wait_time)
                    continue
                raise

        logger.error(f"All {self.retry_attempts} attempts failed for {func.__name__}")
        raise PikPakError(
            f"All {self.retry_attempts} attempts failed. Last error: {str(last_exception)}"
        )

    def list_files(self, path: str = "/") -> List[Dict[str, Any]]:
        """
        列出云盘指定路径下的文件/文件夹

        Args:
            path: 云盘路径

        Returns:
            文件列表
        """
        if path is None or path.strip() == "":
            path = "/"

        def _list_files():
            files = self.rclone_adapter.list_directory(path)
            formatted_files = []
            for file_info in files:
                formatted_file = {
                    "id": file_info.get("ID", ""),
                    "name": file_info.get("Name", ""),
                    "path": file_info.get("Path", ""),
                    "size": file_info.get("Size", 0),
                    "type": "folder" if file_info.get("IsDir", False) else "file",
                    "modified_time": file_info.get("ModTime", ""),
                    "mime_type": file_info.get("MimeType", ""),
                }
                formatted_files.append(formatted_file)
            return formatted_files

        return self._execute_with_retry(_list_files)

    def get_file_details(self, path: str) -> Dict[str, Any]:
        """
        获取文件/文件夹详情

        Args:
            path: 云盘路径

        Returns:
            文件详情字典
        """
        if not path or path.strip() == "":
            raise InvalidPathError("路径不能为空")

        def _get_file_details():
            file_info = self.rclone_adapter.get_file_details(path)
            return {
                "id": file_info.get("ID", ""),
                "name": file_info.get("Name", ""),
                "path": file_info.get("Path", ""),
                "type": "folder" if file_info.get("IsDir", False) else "file",
                "size": file_info.get("Size", 0),
                "mime_type": file_info.get("MimeType", ""),
                "created_time": file_info.get("Created", ""),
                "modified_time": file_info.get("ModTime", ""),
            }

        return self._execute_with_retry(_get_file_details)

    def move_item(self, source_path: str, destination_path: str) -> Dict[str, Any]:
        """
        移动文件/文件夹

        Args:
            source_path: 源路径
            destination_path: 目标路径

        Returns:
            操作结果
        """
        if not source_path or source_path.strip() == "":
            raise InvalidPathError("源路径不能为空")
        if not destination_path or destination_path.strip() == "":
            raise InvalidPathError("目标路径不能为空")

        def _move_item():
            if not self.rclone_adapter.item_exists(source_path):
                raise FileNotFoundError(f"源路径不存在: {source_path}")

            dest_parent = str(Path(destination_path).parent)
            if dest_parent != "." and not self.rclone_adapter.item_exists(dest_parent):
                logger.info(f"目标父目录不存在，正在创建: {dest_parent}")
                self.rclone_adapter.create_directory(dest_parent)

            success = self.rclone_adapter.move_item(source_path, destination_path)
            if success:
                return {
                    "success": True,
                    "message": f"成功将 '{source_path}' 移动到 '{destination_path}'",
                }
            else:
                return {
                    "success": False,
                    "message": f"移动失败: '{source_path}' 到 '{destination_path}'",
                }

        return self._execute_with_retry(_move_item)

    def delete_item(self, path: str) -> Dict[str, Any]:
        """
        删除文件/文件夹（禁止删除根目录）

        Args:
            path: 云盘路径

        Returns:
            操作结果
        """
        if not path or path.strip() == "":
            raise InvalidPathError("路径不能为空")
        if path == "/" or path == "":
            raise InvalidPathError("禁止删除根目录")

        def _delete_item():
            if not self.rclone_adapter.item_exists(path):
                raise FileNotFoundError(f"路径不存在: {path}")

            success = self.rclone_adapter.delete_item(path)
            if success:
                return {"success": True, "message": f"成功删除 '{path}'"}
            else:
                return {"success": False, "message": f"删除失败: '{path}'"}

        return self._execute_with_retry(_delete_item)

    def cloud_download(
        self, urls: List[str], destination_folder: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        添加云下载任务

        Args:
            urls: 下载链接列表
            destination_folder: 目标文件夹

        Returns:
            添加结果
        """
        if not urls:
            raise InvalidPathError("下载链接列表不能为空")

        target_folder = destination_folder or self.default_download_dir

        def _cloud_download():
            result = self.rclone_adapter.cloud_download_add(urls, target_folder)

            total = result.get("total_urls", 0)
            added = len(result.get("added_tasks", []))
            failed = len(result.get("failed_urls", []))

            return {
                "success": failed == 0,
                "data": {
                    "total_urls": total,
                    "added_tasks": result.get("added_tasks", []),
                    "failed_urls": result.get("failed_urls", []),
                    "target_folder": target_folder,
                    "message": f"成功添加 {added} 个云下载任务，{failed} 个失败",
                },
            }

        return self._execute_with_retry(_cloud_download)

    def _prepare_sync_path(self, cloud_path: str, local_path: str) -> tuple:
        """
        准备同步路径，创建必要的目录结构

        Args:
            cloud_path: 云盘路径
            local_path: 本地路径

        Returns:
            (云盘完整路径, 本地完整路径, 任务ID)
        """
        task_id = f"sync_{int(time.time() * 1000)}"

        # 确保云盘路径格式正确
        if not cloud_path.startswith("/"):
            cloud_path = "/" + cloud_path

        # 确保本地路径存在
        Path(local_path).mkdir(parents=True, exist_ok=True)

        return cloud_path, local_path, task_id
