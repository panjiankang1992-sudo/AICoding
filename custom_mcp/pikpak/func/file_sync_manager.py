import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

from .exceptions import InvalidPathError
from .pikpak_operations import PikPakOperations
from custom_mcp.config import Config  # 替换为静态配置
from custom_mcp import logger


@dataclass
class SyncTask:
    """同步任务数据类"""
    task_id: str
    source_path: str
    destination_path: str
    status: str = "pending"  # pending, running, completed, failed
    progress: float = 0.0
    start_time: float = field(default_factory=time.time)
    end_time: float = 0
    error_message: Optional[str] = None
    thread_id: Optional[str] = None


class FileSyncManager:
    """
    文件同步管理器，支持并发文件同步操作
    """

    def __init__(self, pikpak_ops: PikPakOperations = None):
        """
        初始化文件同步管理器（已移除 ConfigHandler）
        """
        # 直接从静态配置读取
        self.max_concurrent_transfers = Config.get_pikpak("max_concurrent_transfers")

        # 业务对象
        self.pikpak_ops = pikpak_ops or PikPakOperations()

        # 任务存储
        self.tasks: Dict[str, SyncTask] = {}
        self._lock = threading.Lock()

    def _generate_task_id(self) -> str:
        return f"sync_task_{int(time.time() * 1000)}_{len(self.tasks)}"

    def sync_to_local(self, cloud_path: str, local_path: str) -> Dict[str, Any]:
        if not cloud_path or cloud_path.strip() == "":
            raise InvalidPathError("云盘路径不能为空")
        if not local_path or local_path.strip() == "":
            raise InvalidPathError("本地路径不能为空")

        task_id = self._generate_task_id()

        with self._lock:
            self.tasks[task_id] = SyncTask(
                task_id=task_id,
                source_path=cloud_path,
                destination_path=local_path
            )

        try:
            with self._lock:
                task = self.tasks[task_id]
                task.status = "running"
                task.thread_id = threading.current_thread().name

            logger.info(f"Starting sync task {task_id}: {cloud_path} -> {local_path}")
            result = self.pikpak_ops.sync_to_local(cloud_path, local_path)

            with self._lock:
                task = self.tasks[task_id]
                task.status = "completed"
                task.progress = 1.0
                task.end_time = time.time()

            logger.info(f"Completed sync task {task_id}: {result}")

            return {
                "success": True,
                "task_id": task_id,
                "message": f"同步任务完成: {result.get('message', 'Unknown')}"
            }

        except Exception as e:
            logger.error(f"Sync task {task_id} failed: {str(e)}")

            with self._lock:
                task = self.tasks[task_id]
                task.status = "failed"
                task.error_message = str(e)
                task.end_time = time.time()

            return {
                "success": False,
                "task_id": task_id,
                "error": str(e),
                "message": f"同步任务失败: {str(e)}"
            }

    def sync_multiple_items(self, sync_pairs: List[Dict[str, str]]) -> Dict[str, Any]:
        if not sync_pairs:
            raise ValueError("同步对列表不能为空")

        batch_id = f"batch_sync_{int(time.time() * 1000)}"
        futures = []
        results = []

        with ThreadPoolExecutor(max_workers=self.max_concurrent_transfers) as executor:
            for pair in sync_pairs:
                cloud_path = pair.get('cloud_path')
                local_path = pair.get('local_path')

                if not cloud_path or not local_path:
                    logger.error(f"Invalid sync pair: {pair}")
                    results.append({
                        "success": False,
                        "error": "Invalid sync pair, missing cloud_path or local_path",
                        "cloud_path": cloud_path,
                        "local_path": local_path
                    })
                    continue

                future = executor.submit(self._execute_single_sync, cloud_path, local_path)
                futures.append((future, cloud_path, local_path))

            for future, cloud_path, local_path in futures:
                try:
                    result = future.result()
                    result['cloud_path'] = cloud_path
                    result['local_path'] = local_path
                    results.append(result)
                except Exception as e:
                    results.append({
                        "success": False,
                        "error": str(e),
                        "cloud_path": cloud_path,
                        "local_path": local_path
                    })

        return {
            "batch_id": batch_id,
            "total_tasks": len(sync_pairs),
            "successful_tasks": len([r for r in results if r["success"]]),
            "failed_tasks": len([r for r in results if not r["success"]]),
            "results": results
        }

    def _execute_single_sync(self, cloud_path: str, local_path: str) -> Dict[str, Any]:
        try:
            return self.sync_to_local(cloud_path, local_path)
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"同步失败: {str(e)}"
            }

    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            if task_id not in self.tasks:
                return None

            task = self.tasks[task_id]
            return {
                "task_id": task.task_id,
                "source_path": task.source_path,
                "destination_path": task.destination_path,
                "status": task.status,
                "progress": task.progress,
                "start_time": task.start_time,
                "end_time": task.end_time,
                "error_message": task.error_message,
                "thread_id": task.thread_id
            }

    def cancel_task(self, task_id: str) -> bool:
        with self._lock:
            if task_id not in self.tasks:
                return False

            task = self.tasks[task_id]
            if task.status in ['completed', 'failed']:
                return False

            task.status = 'cancelled'
            task.end_time = time.time()
            task.error_message = "Task cancelled by user"
            return True

    def cleanup_completed_tasks(self, retain_last_n: int = 10) -> int:
        with self._lock:
            completed_tasks = {
                tid: t for tid, t in self.tasks.items()
                if t.status in ['completed', 'failed', 'cancelled']
            }

            sorted_tasks = sorted(completed_tasks.items(), key=lambda x: x[1].start_time, reverse=True)
            tasks_to_remove = sorted_tasks[retain_last_n:]

            for task_id, _ in tasks_to_remove:
                del self.tasks[task_id]

            return len(tasks_to_remove)