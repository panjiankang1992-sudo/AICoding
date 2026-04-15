"""
RClone Adapter

封装 rclone 命令，提供与 PikPak 云存储交互的统一接口
"""

import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional

from src.core.config import Config
from src.core.logger import logger
from src.services.pikpak.exceptions import RCloneError, NetworkError, FileNotFoundError


class RCloneAdapter:
    """
    RClone 适配器

    封装 rclone 命令，提供云存储文件操作接口
    """

    def __init__(self):
        """初始化 RClone 适配器"""
        self.rclone_path = Config.get("pikpak.rclone_path", "rclone")
        self.remote_name = Config.get("pikpak.remote_name", "mypikpak")
        self.max_retries = Config.get("pikpak.max_retries", 3)

        if not self._check_rclone_availability():
            raise RCloneError(f"rclone 不可用，请检查路径: {self.rclone_path}")

    def _check_rclone_availability(self) -> bool:
        """检查 rclone 是否可用"""
        try:
            result = subprocess.run(
                [self.rclone_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                encoding="utf-8",
                errors="replace",
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _run_command(self, cmd: List[str], timeout: int = 300) -> Dict[str, Any]:
        """
        通用 rclone 命令执行器

        Args:
            cmd: 命令列表
            timeout: 超时时间（秒）

        Returns:
            执行结果字典
        """
        try:
            logger.info(f"执行 rclone 命令: {' '.join(cmd)}")

            # 添加优化参数
            if cmd and cmd[0] == self.rclone_path:
                optimized_cmd = (
                    [cmd[0]]
                    + [
                        "--fast-list",
                        "--transfers=8",
                        "--timeout=300s",
                        "--retries=3",
                        "--low-level-retries=5",
                    ]
                    + cmd[1:]
                )
            else:
                optimized_cmd = cmd

            result = subprocess.run(
                optimized_cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
            )

            stdout = result.stdout.strip() if result.stdout else ""
            stderr = result.stderr.strip() if result.stderr else ""

            if result.returncode != 0:
                error_msg = stderr or stdout or f"返回码: {result.returncode}"
                logger.error(f"rclone 执行失败 (code={result.returncode}): {error_msg}")
                raise RCloneError(f"rclone 执行失败: {error_msg}")

            # 尝试解析 JSON 输出
            if stdout:
                try:
                    return json.loads(stdout)
                except json.JSONDecodeError:
                    return {"output": stdout, "success": True}

            return {"success": True}

        except subprocess.TimeoutExpired:
            logger.error(f"rclone 命令超时 ({timeout}s)")
            raise NetworkError(f"rclone 命令超时 ({timeout}s)")
        except FileNotFoundError:
            raise RCloneError(f"rclone 不可用: {self.rclone_path}")
        except RCloneError:
            raise
        except Exception as e:
            logger.error(f"rclone 命令异常: {str(e)}")
            raise RCloneError(f"rclone 命令异常: {str(e)}")

    def list_directory(self, path: str = "/") -> List[Dict[str, Any]]:
        """
        列出目录内容

        Args:
            path: 云盘路径

        Returns:
            文件列表
        """
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "lsjson", full_path, "--max-depth", "1"]
            result = self._run_command(cmd)

            if isinstance(result, dict) and "output" in result:
                try:
                    return json.loads(result["output"])
                except json.JSONDecodeError:
                    logger.error(f"解析 lsjson 输出失败: {result['output']}")
                    return []

            return result if isinstance(result, list) else []

        except Exception as e:
            logger.error(f"列出目录失败 {path}: {str(e)}")
            raise

    def get_file_details(self, path: str) -> Dict[str, Any]:
        """
        获取文件/文件夹详细信息

        Args:
            path: 云盘路径

        Returns:
            文件详情字典
        """
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "lsjson", full_path]
            result = self._run_command(cmd)

            if isinstance(result, list) and len(result) > 0:
                return result[0]
            if isinstance(result, dict) and result:
                return result

            raise FileNotFoundError(f"文件不存在: {path}")

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"获取文件详情失败 {path}: {str(e)}")
            raise

    def item_exists(self, path: str) -> bool:
        """
        检查文件/文件夹是否存在

        Args:
            path: 云盘路径

        Returns:
            是否存在
        """
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "lsjson", full_path]
            self._run_command(cmd)
            return True
        except FileNotFoundError:
            return False
        except Exception:
            return False

    def move_item(self, source_path: str, dest_path: str) -> bool:
        """
        移动文件/文件夹

        Args:
            source_path: 源路径
            dest_path: 目标路径

        Returns:
            是否成功
        """
        try:
            source = f"{self.remote_name}:{source_path}"
            dest = f"{self.remote_name}:{dest_path}"

            if not self.item_exists(source_path):
                raise FileNotFoundError(f"源路径不存在: {source_path}")

            cmd = [self.rclone_path, "moveto", source, dest]
            self._run_command(cmd)
            return True

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"移动文件失败: {str(e)}")
            raise

    def delete_item(self, path: str) -> bool:
        """
        删除文件/文件夹

        Args:
            path: 云盘路径

        Returns:
            是否成功
        """
        try:
            # 禁止删除根目录
            if path == "/" or path == "":
                raise RCloneError("禁止删除根目录")

            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "purge", full_path]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"删除文件失败: {str(e)}")
            raise

    def copy_to_local(self, cloud_path: str, local_path: str) -> bool:
        """
        复制文件到本地

        Args:
            cloud_path: 云盘路径
            local_path: 本地路径

        Returns:
            是否成功
        """
        try:
            cloud_full = f"{self.remote_name}:{cloud_path}"
            cmd = [self.rclone_path, "copyto", cloud_full, local_path]
            self._run_command(cmd, timeout=600)
            return True

        except Exception as e:
            logger.error(f"复制到本地失败: {str(e)}")
            raise

    def download_file(
        self,
        cloud_path: str,
        local_path: str,
        progress_callback: Optional[callable] = None,
    ) -> bool:
        """
        下载文件到本地（带进度回调）

        Args:
            cloud_path: 云盘路径
            local_path: 本地路径
            progress_callback: 进度回调函数

        Returns:
            是否成功
        """
        try:
            # 确保本地目录存在
            Path(local_path).parent.mkdir(parents=True, exist_ok=True)

            cloud_full = f"{self.remote_name}:{cloud_path}"
            cmd = [self.rclone_path, "copyto", cloud_full, local_path, "--progress"]

            # 使用 Popen 获取实时进度
            import subprocess as sp

            process = sp.Popen(
                cmd,
                stdout=sp.PIPE,
                stderr=sp.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            for line in process.stdout:
                if progress_callback and line.strip():
                    progress_callback(line)

            process.wait()

            if process.returncode != 0:
                raise RCloneError(f"下载失败，返回码: {process.returncode}")

            return True

        except Exception as e:
            logger.error(f"下载文件失败: {str(e)}")
            raise

    def create_directory(self, path: str) -> bool:
        """
        创建目录

        Args:
            path: 云盘路径

        Returns:
            是否成功
        """
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "mkdir", full_path]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"创建目录失败: {str(e)}")
            raise

    def cloud_download_add(
        self, urls: List[str], destination_folder: str = "/downloads"
    ) -> Dict[str, Any]:
        """
        添加云下载任务

        Args:
            urls: 下载链接列表
            destination_folder: 目标文件夹

        Returns:
            添加结果
        """
        try:
            full_dest = f"{self.remote_name}:{destination_folder}"

            added_tasks = []
            failed_urls = []

            for url in urls:
                try:
                    # 使用 rclone backend addurl 命令
                    cmd = [
                        self.rclone_path,
                        "backend",
                        "addurl",
                        self.remote_name,
                        url,
                        full_dest,
                    ]
                    result = self._run_command(cmd, timeout=60)

                    task_id = f"pikpak_task_{int(time.time() * 1000)}"
                    added_tasks.append(
                        {"url": url, "task_id": task_id, "status": "pending"}
                    )
                    logger.info(f"添加下载任务成功: {url}")

                except Exception as e:
                    logger.error(f"添加下载任务失败: {url}, {str(e)}")
                    failed_urls.append({"url": url, "error": str(e)})

            return {
                "total_urls": len(urls),
                "added_tasks": added_tasks,
                "failed_urls": failed_urls,
                "target_folder": destination_folder,
            }

        except Exception as e:
            logger.error(f"云下载添加失败: {str(e)}")
            raise RCloneError(f"云下载添加失败: {str(e)}")


# 添加 time 导入
import time
