"""
文件扫描任务模块

提供文件扫描相关的任务封装，支持手动触发和定时调度。
遵循项目已有的任务模块模式（参照 email_tasks.py）。
"""
from __future__ import annotations



from src.core.logger import logger
from src.services.file_scanner.scanner import ScannerService
from src.services.file_scanner.scheduler import FileScanScheduler


# 全局调度器实例
_scheduler: FileScanScheduler | None = None


def get_scheduler(
    datasource: str = "default", database: str | None = None
) -> FileScanScheduler:
    """
    获取文件扫描调度器实例（单例模式）

    Args:
        datasource: MySQL 数据源名称
        database: 数据库名称

    Returns:
        FileScanScheduler 实例
    """
    global _scheduler
    if _scheduler is None:
        _scheduler = FileScanScheduler(datasource=datasource, database=database)
    return _scheduler


def trigger_scan(scan_dirs: list[str | None] = None) -> dict:
    """
    手动触发一次文件扫描

    Args:
        scan_dirs: 可选的扫描目录列表，为空则使用配置中的目录

    Returns:
        扫描结果字典
    """
    logger.info(f"手动触发文件扫描任务: scan_dirs={scan_dirs}")
    scanner = ScannerService()
    result = scanner.scan_directory(scan_dirs=scan_dirs)

    return {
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
    }


def start_scheduled_scan(
    datasource: str = "default", database: str | None = None
) -> None:
    """
    启动定时扫描任务

    从 config.yaml 读取 cron 配置并启动 APScheduler 调度器。

    Args:
        datasource: MySQL 数据源名称
        database: 数据库名称
    """
    logger.info("启动文件扫描定时任务")
    scheduler = get_scheduler(datasource=datasource, database=database)
    scheduler.start()


def stop_scheduled_scan() -> None:
    """停止定时扫描任务"""
    logger.info("停止文件扫描定时任务")
    global _scheduler
    if _scheduler is not None:
        _scheduler.stop()
