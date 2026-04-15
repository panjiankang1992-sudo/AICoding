"""
Sync Manager

提供异步并发同步功能，支持文件夹级别的子文件并发下载
"""

import asyncio
import time
from pathlib import Path
from typing import Dict, List, Any

from src.core.config import Config
from src.core.logger import logger
from src.services.pikpak.rclone_adapter import RCloneAdapter
from src.services.pikpak.exceptions import PikPakError


class SyncManager:
    """
    文件同步管理器

    使用 asyncio 实现文件夹级别的并发下载
    """

    def __init__(self):
        """初始化同步管理器"""
        self.max_concurrent_transfers = Config.get("pikpak.max_concurrent_transfers", 5)
        self.retry_attempts = Config.get("pikpak.max_retries", 3)
        self.rclone_adapter = RCloneAdapter()

    async def sync_to_local(self, cloud_path: str, local_path: str) -> Dict[str, Any]:
        """
        同步云盘文件夹到本地

        Args:
            cloud_path: 云盘路径
            local_path: 本地路径

        Returns:
            同步结果
        """
        task_id = f"sync_folder_{int(time.time() * 1000)}"
        logger.info(f"[{task_id}] 开始同步文件夹: {cloud_path} -> {local_path}")

        try:
            # 获取云盘文件列表
            files = self.rclone_adapter.list_directory(cloud_path)

            if not files:
                logger.info(f"[{task_id}] 云盘文件夹为空: {cloud_path}")
                return {
                    "success": True,
                    "message": "云盘文件夹为空",
                    "type": "folder",
                    "total_files": 0,
                    "success_files": 0,
                    "local_path": local_path,
                    "task_id": task_id,
                }

            # 过滤文件（排除文件夹）
            file_list = [f for f in files if not f.get("IsDir", False)]
            folder_list = [f for f in files if f.get("IsDir", False)]

            total_files = len(file_list)
            success_files = 0
            failed_files = []
            in_progress_count = 0

            logger.info(
                f"[{task_id}] 发现 {total_files} 个文件, {len(folder_list)} 个子文件夹, 最大并发数: {self.max_concurrent_transfers}"
            )

            # 使用信号量限制并发数
            semaphore = asyncio.Semaphore(self.max_concurrent_transfers)

            # 创建下载任务
            async def download_with_semaphore(file_info: Dict, index: int) -> Dict:
                nonlocal in_progress_count
                async with semaphore:
                    in_progress_count += 1
                    current_progress = f"{index + 1}/{total_files}"
                    logger.info(
                        f"[{task_id}] 进度: [{current_progress}] 并发下载中... ({in_progress_count} 个进行中)"
                    )
                    result = await self._download_single_file(
                        file_info, cloud_path, local_path, task_id, current_progress
                    )
                    in_progress_count -= 1
                    return result

            # 并发下载所有文件
            download_tasks = [
                download_with_semaphore(f, i) for i, f in enumerate(file_list)
            ]

            results = await asyncio.gather(*download_tasks, return_exceptions=True)

            # 统计结果
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    failed_files.append(
                        {"file": file_list[i].get("Name", ""), "error": str(result)}
                    )
                    logger.warning(
                        f"[{task_id}] 文件下载失败: {file_list[i].get('Name', '')}"
                    )
                elif isinstance(result, dict) and result.get("success"):
                    success_files += 1
                    logger.info(
                        f"[{task_id}] 文件下载成功: {file_list[i].get('Name', '')}"
                    )
                else:
                    failed_files.append(
                        {
                            "file": file_list[i].get("Name", ""),
                            "error": result.get("error", "未知错误"),
                        }
                    )

            # 递归同步子文件夹
            for folder in folder_list:
                sub_cloud_path = folder.get("Path", "")
                sub_folder_name = folder.get("Name", "")
                sub_local_path = str(Path(local_path) / sub_folder_name)

                logger.info(f"[{task_id}] 递归同步子文件夹: {sub_cloud_path}")

                sub_result = await self.sync_to_local(sub_cloud_path, sub_local_path)
                success_files += sub_result.get("success_files", 0)
                total_files += sub_result.get("total_files", 0)

            # 组装最终结果
            if failed_files:
                message = (
                    f"文件夹同步完成，{success_files}/{total_files} 个文件下载成功"
                )
                logger.warning(f"[{task_id}] {message}, 失败文件: {len(failed_files)}")
            else:
                message = f"文件夹同步完成，所有 {total_files} 个文件下载成功并已备份"
                logger.info(f"[{task_id}] {message}")

            return {
                "success": len(failed_files) == 0,
                "message": message,
                "type": "folder",
                "total_files": total_files,
                "success_files": success_files,
                "local_path": local_path,
                "task_id": task_id,
                "failed_files": failed_files[:10]
                if failed_files
                else [],  # 最多返回10个失败文件
            }

        except Exception as e:
            logger.error(f"[{task_id}] 文件夹同步失败: {str(e)}")
            return {
                "success": False,
                "message": f"文件夹同步失败: {str(e)}",
                "type": "folder",
                "total_files": 0,
                "success_files": 0,
                "local_path": local_path,
                "task_id": task_id,
            }

    async def _download_single_file(
        self,
        file_info: Dict,
        cloud_path: str,
        local_path: str,
        parent_task_id: str,
        progress: str = "",
    ) -> Dict[str, Any]:
        """
        下载单个文件

        Args:
            file_info: 文件信息
            cloud_path: 云盘路径
            local_path: 本地路径
            parent_task_id: 父任务ID
            progress: 进度信息

        Returns:
            下载结果
        """
        file_name = file_info.get("Name", "")
        file_size = file_info.get("Size", 0)

        if not file_name:
            return {"success": False, "error": "文件名为空"}

        file_task_id = f"{parent_task_id}_{file_name}"

        try:
            # 构造完整路径
            cloud_full_path = (
                f"{cloud_path}/{file_name}" if cloud_path != "/" else f"/{file_name}"
            )
            local_file_path = str(Path(local_path) / file_name)

            # 确保本地目录存在
            Path(local_path).mkdir(parents=True, exist_ok=True)

            progress_prefix = f"[{progress}] " if progress else ""
            logger.info(
                f"[{file_task_id}] {progress_prefix}开始下载: {cloud_full_path} ({self._format_size(file_size)})"
            )

            # 执行下载
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self.rclone_adapter.copy_to_local(
                    cloud_full_path, local_file_path
                ),
            )

            logger.info(f"[{file_task_id}] 下载完成: {local_file_path}")

            return {
                "success": True,
                "file": file_name,
                "local_path": local_file_path,
                "size": file_size,
            }

        except Exception as e:
            logger.error(f"[{file_task_id}] 下载失败: {str(e)}")
            return {"success": False, "file": file_name, "error": str(e)}

    async def sync_single_file(
        self, cloud_path: str, local_path: str
    ) -> Dict[str, Any]:
        """
        同步单个文件到本地

        Args:
            cloud_path: 云盘文件路径
            local_path: 本地路径

        Returns:
            同步结果
        """
        task_id = f"sync_file_{int(time.time() * 1000)}"

        try:
            # 获取文件详情
            file_info = self.rclone_adapter.get_file_details(cloud_path)

            if file_info.get("IsDir", False):
                raise PikPakError("不支持同步文件夹，请使用 sync_to_local")

            # 确保本地目录存在
            Path(local_path).parent.mkdir(parents=True, exist_ok=True)

            logger.info(f"[{task_id}] 开始下载文件: {cloud_path} -> {local_path}")

            # 执行下载
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None, lambda: self.rclone_adapter.copy_to_local(cloud_path, local_path)
            )

            logger.info(f"[{task_id}] 文件下载完成: {local_path}")

            return {
                "success": True,
                "message": f"文件下载成功",
                "type": "single_file",
                "local_path": local_path,
                "task_id": task_id,
            }

        except Exception as e:
            logger.error(f"[{task_id}] 文件同步失败: {str(e)}")
            return {
                "success": False,
                "message": f"文件同步失败: {str(e)}",
                "type": "single_file",
                "local_path": local_path,
                "task_id": task_id,
            }

    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"
