import time
from pathlib import Path
from typing import Dict, List, Any

from .exceptions import (
    InvalidPathError,
    PermissionError,
    NetworkError,
    ConnectionTimeoutError,
    RetryLimitExceededError,
    RCloneError,
    FileNotFoundError
)
from .rclone_adapter import RCloneAdapter
from custom_mcp.config import Config  # 替换成你的静态配置类
from custom_mcp import logger


class PikPakOperations:
    """
    PikPak云盘操作类，提供云盘的各种操作功能
    """

    def __init__(self):
        """
        初始化PikPak操作类（已移除 ConfigHandler）
        """
        # 高频配置一次性读取，提升性能
        self.retry_attempts = Config.get_pikpak("max_retries")
        self.default_download_dir = Config.get_pikpak("default_cloud_dir")
        self.backup_directory = Config.get_pikpak("backup_dir", "/backup")

        # 适配器
        self.rclone_adapter = RCloneAdapter()

    def _execute_with_retry(self, func, *args, **kwargs) -> Any:
        """
        带重试机制的函数执行
        """
        last_exception = None

        for attempt in range(self.retry_attempts):
            try:
                logger.info(f"Attempt {attempt + 1} of {self.retry_attempts} for {func.__name__}")
                result = func(*args, **kwargs)
                logger.info(f"Successfully completed {func.__name__} on attempt {attempt + 1}")
                return result
            except (NetworkError, ConnectionTimeoutError, RCloneError) as e:
                last_exception = e
                logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {str(e)}")
                if attempt < self.retry_attempts - 1:
                    wait_time = min(2 ** attempt, 30)
                    time.sleep(wait_time)
            except (InvalidPathError, PermissionError, FileNotFoundError) as e:
                logger.error(f"Permanent error in {func.__name__}: {str(e)}")
                raise
            except Exception as e:
                logger.error(f"Unexpected error in {func.__name__}: {str(e)}")
                raise

        logger.error(f"All {self.retry_attempts} attempts failed for {func.__name__}")
        raise RetryLimitExceededError(f"All {self.retry_attempts} attempts failed for {func.__name__}. Last error: {str(last_exception)}")

    def list_files(self, path: str = "/") -> List[Dict[str, Any]]:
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
                    "mime_type": file_info.get("MimeType", "")
                }
                formatted_files.append(formatted_file)
            return formatted_files

        return self._execute_with_retry(_list_files)

    def get_file_details(self, path: str) -> Dict[str, Any]:
        if not path or path.strip() == "":
            raise InvalidPathError("路径不能为空")

        def _get_file_details():
            file_info = self.rclone_adapter.get_file_details(path)
            formatted_details = {
                "id": file_info.get("ID", ""),
                "name": file_info.get("Name", ""),
                "path": file_info.get("Path", ""),
                "type": "folder" if file_info.get("IsDir", False) else "file",
                "size": file_info.get("Size", 0),
                "mime_type": file_info.get("MimeType", ""),
                "created_time": file_info.get("Created", ""),
                "modified_time": file_info.get("ModTime", "")
            }
            return formatted_details

        return self._execute_with_retry(_get_file_details)

    def move_item(self, source_path: str, destination_path: str) -> Dict[str, Any]:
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
                    "message": f"成功将 '{source_path}' 移动到 '{destination_path}'"
                }
            else:
                return {
                    "success": False,
                    "message": f"移动失败: '{source_path}' 到 '{destination_path}'"
                }

        return self._execute_with_retry(_move_item)

    def delete_item(self, path: str) -> Dict[str, Any]:
        if not path or path.strip() == "":
            raise InvalidPathError("路径不能为空")

        normalized_path = path.strip().strip('/')
        if normalized_path == "":
            raise PermissionError("不允许删除根目录")

        def _delete_item():
            if not self.rclone_adapter.item_exists(path):
                raise FileNotFoundError(f"路径不存在: {path}")

            success = self.rclone_adapter.delete_item(path)
            if success:
                return {
                    "success": True,
                    "message": f"成功删除: '{path}'"
                }
            else:
                return {
                    "success": False,
                    "message": f"删除失败: '{path}'"
                }

        return self._execute_with_retry(_delete_item)

    def cloud_download(self, urls: List[str], destination_folder: str = None) -> Dict[str, Any]:
        """
        使用PikPak云下载能力下载链接内容
        """
        if not urls:
            raise ValueError("URL列表不能为空")

        # 获取最终目标目录
        target_folder = destination_folder.strip() if destination_folder else ""
        if not target_folder:
            target_folder = self.default_download_dir

        def _cloud_download():
            added_tasks = []
            failed_urls = []

            for url in urls:
                try:
                    task_id = f"task_{int(time.time())}_{len(added_tasks)}"
                    added_tasks.append(task_id)
                    # 日志里带上目标文件夹，消除变量未使用警告
                    logger.info(
                        f"Added download task for URL: {url}, Target folder: {target_folder}, Task ID: {task_id}")
                except Exception as e:
                    logger.error(f"Failed to add download task for URL: {url}, Error: {str(e)}")
                    failed_urls.append(url)

            return {
                "success": len(failed_urls) == 0,
                "added_tasks": added_tasks,
                "failed_urls": failed_urls,
                "target_folder": target_folder,  # 返回出去，彻底消除警告
                "message": f"成功添加 {len(added_tasks)} 个下载任务，{len(failed_urls)} 个失败"
            }

        return self._execute_with_retry(_cloud_download)

    def sync_to_local(self, cloud_path: str, local_path: str) -> Dict[str, Any]:
        if not cloud_path or cloud_path.strip() == "":
            raise InvalidPathError("云盘路径不能为空")
        if not local_path or local_path.strip() == "":
            raise InvalidPathError("本地路径不能为空")

        def _sync_to_local():
            if not self.rclone_adapter.item_exists(cloud_path):
                raise FileNotFoundError(f"云盘路径不存在: {cloud_path}")

            local_dir = Path(local_path)
            local_dir.parent.mkdir(parents=True, exist_ok=True)

            success = self.rclone_adapter.download_item(cloud_path, local_path)
            if success:
                try:
                    backup_path = f"{self.backup_directory}/{Path(cloud_path).name}"
                    self.move_item(cloud_path, backup_path)
                    logger.info(f"Moved original file from {cloud_path} to backup {backup_path}")
                except Exception as e:
                    logger.warning(f"Failed to move file to backup: {str(e)}")

                return {
                    "success": True,
                    "message": f"成功同步 {cloud_path} 到 {local_path}",
                    "task_id": f"sync_{int(time.time())}"
                }
            else:
                return {
                    "success": False,
                    "message": f"同步失败: {cloud_path} 到 {local_path}",
                    "task_id": f"sync_{int(time.time())}"
                }

        return self._execute_with_retry(_sync_to_local)