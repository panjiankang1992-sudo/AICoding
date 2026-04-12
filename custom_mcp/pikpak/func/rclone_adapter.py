import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any

from .exceptions import RCloneError, ConnectionTimeoutError, FileNotFoundError
from custom_mcp import logger
from custom_mcp.config import Config


class RCloneAdapter:
    """
    RClone适配器，用于与PikPak云存储进行交互
    """

    def __init__(self):
        """
        初始化RClone适配器
        """
        # 高频配置提取为局部变量（只读取一次，提升性能）
        self.rclone_path = Config.get_pikpak("rclone_path")
        self.remote_name = Config.get_pikpak("remote_name")

        # 检查rclone是否可用
        if not self._check_rclone_availability():
            raise RCloneError(f"rclone not found at path: {self.rclone_path}")

    def _check_rclone_availability(self) -> bool:
        """
        检查rclone是否可用
        """
        try:
            rclone_cmd = [self.rclone_path, "--version"]
            result = subprocess.run(
                rclone_cmd,
                capture_output=True,
                text=True,
                timeout=10,
                encoding='utf-8',
                errors='replace'
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _run_command(self, cmd: List[str], timeout: int = 18000) -> Dict[str, Any]:
        """
        执行rclone命令（已修复编码崩溃 + None.strip() 问题 + PikPak超时）
        """
        try:
            logger.info(f"Executing rclone command: {' '.join(cmd)}")

            # ====================== PikPak 专用优化 ======================
            pikpak_args = [
                "--fast-list",
                "--transfers=8",
                "--timeout=3000s",
                "--retries=2",
                "--low-level-retries=3"
            ]

            if cmd[0] == self.rclone_path:
                cmd = cmd[:1] + pikpak_args + cmd[1:]
            # ============================================================

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding='utf-8',
                errors='replace'
            )

            stdout = result.stdout.strip() if result.stdout else ""
            stderr = result.stderr.strip() if result.stderr else ""

            if result.returncode != 0:
                logger.error(f"rclone command failed: {stderr}")
                raise RCloneError(f"rclone command failed: {stderr}")

            if stdout:
                try:
                    return json.loads(stdout)
                except json.JSONDecodeError:
                    return {"output": stdout}
            return {}

        except subprocess.TimeoutExpired:
            logger.error(f"rclone command timed out after {timeout}s")
            raise ConnectionTimeoutError(f"rclone command timed out after {timeout}s")

        except Exception as e:
            logger.error(f"Error executing rclone command: {str(e)}")
            raise RCloneError(f"Error executing rclone command: {str(e)}")

    def list_directory(self, path: str = "/") -> List[Dict[str, Any]]:
        """
        列出目录内容
        """
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [
                self.rclone_path,
                "lsjson",
                full_path,
                "--max-depth", "1"
            ]
            result = self._run_command(cmd)

            if isinstance(result, dict) and "output" in result:
                try:
                    return json.loads(result["output"])
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse rclone output: {result['output']}")
                    return []

            return result if isinstance(result, list) else []

        except Exception as e:
            logger.error(f"Error listing directory {path}: {str(e)}")
            raise

    def get_file_details(self, path: str) -> Dict[str, Any]:
        """
        获取文件详细信息
        """
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "lsjson", full_path]
            result = self._run_command(cmd)

            if isinstance(result, list) and len(result) > 0:
                return result[0]
            if isinstance(result, dict) and result:
                return result

            raise FileNotFoundError(f"File not found: {path}")

        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error getting file details for {path}: {str(e)}")
            raise

    def move_item(self, source_path: str, dest_path: str) -> bool:
        try:
            source = f"{self.remote_name}:{source_path}"
            dest = f"{self.remote_name}:{dest_path}"

            if not self.item_exists(source_path):
                raise FileNotFoundError(f"Source path does not exist: {source_path}")

            cmd = [self.rclone_path, "moveto", source, dest]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"Error moving item: {str(e)}")
            raise

    def copy_item(self, source_path: str, dest_path: str) -> bool:
        try:
            source = f"{self.remote_name}:{source_path}"
            dest = f"{self.remote_name}:{dest_path}"

            if not self.item_exists(source_path):
                raise FileNotFoundError(f"Source path does not exist: {source_path}")

            cmd = [self.rclone_path, "copyto", source, dest]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"Error copying item: {str(e)}")
            raise

    def delete_item(self, path: str) -> bool:
        try:
            if path.strip('/') == '':
                raise PermissionError("Cannot delete root directory")

            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "delete", full_path]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"Error deleting item: {str(e)}")
            raise

    def create_directory(self, path: str) -> bool:
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "mkdir", full_path]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"Error creating directory: {str(e)}")
            raise

    def item_exists(self, path: str) -> bool:
        """
        检查项目是否存在（兼容所有 rclone 版本，替代 stat）
        """
        try:
            full_path = f"{self.remote_name}:{path}"
            cmd = [self.rclone_path, "lsjson", full_path, "--max-depth", "1"]
            result = self._run_command(cmd)

            if isinstance(result, list):
                return len(result) > 0
            return bool(result)

        except RCloneError:
            return False
        except Exception as e:
            logger.error(f"Error checking if item exists at {path}: {str(e)}")
            return False

    def download_item(self, remote_path: str, local_path: str) -> bool:
        try:
            remote_full = f"{self.remote_name}:{remote_path}"
            local_dir = Path(local_path).parent
            local_dir.mkdir(parents=True, exist_ok=True)

            cmd = [self.rclone_path, "copy", remote_full, local_path]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"Error downloading: {str(e)}")
            raise

    def upload_item(self, local_path: str, remote_path: str) -> bool:
        try:
            remote_full = f"{self.remote_name}:{remote_path}"
            cmd = [self.rclone_path, "copy", local_path, remote_full]
            self._run_command(cmd)
            return True

        except Exception as e:
            logger.error(f"Error uploading: {str(e)}")
            raise