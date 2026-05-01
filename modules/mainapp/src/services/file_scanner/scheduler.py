"""
文件扫描调度器

使用 APScheduler 3.x BackgroundScheduler 实现 cron 定时扫描任务。
调度器从 config.yaml 的 file_scanner 节点读取 cron 表达式和开关配置。
"""
from __future__ import annotations



from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.core.config import Config
from src.core.logger import logger
from src.services.file_scanner.scanner import ScannerService
from src.services.file_scanner.config_validator import validate_file_scanner_config


class FileScanScheduler:
    """
    文件扫描定时任务调度器

    基于 APScheduler 3.x BackgroundScheduler，支持 cron 表达式配置。
    调度器在后台线程中运行，支持启动、停止和手动触发。
    """

    def __init__(self, datasource: str = "default", database: str | None = None):
        """
        初始化调度器

        Args:
            datasource: MySQL 数据源名称
            database: 数据库名称
        """
        self._datasource = datasource
        self._database = database
        self._scheduler = BackgroundScheduler()
        self._scanner = ScannerService(datasource=datasource, database=database)
        self._started = False

    def start(self) -> None:
        """
        启动调度器

        先验证配置合法性，再从 config.yaml 读取 file_scanner.cron 和
        file_scanner.enabled 配置，如果 enabled=True 则注册定时扫描任务并启动调度器。
        """
        if self._started:
            logger.warning("文件扫描调度器已在运行中")
            return

        # 配置验证
        is_valid, errors = validate_file_scanner_config()
        if not is_valid:
            for err in errors:
                logger.error(f"配置验证失败，无法启动调度器: {err}")
            return

        # 读取配置
        enabled = Config.get("file_scanner.enabled", False)
        cron_expression = Config.get("file_scanner.cron", "0 2 * * *")

        if not enabled:
            logger.info("文件扫描定时任务已禁用 (file_scanner.enabled=false)")
            return

        # 解析 cron 表达式：分 时 日 月 周
        cron_parts = cron_expression.strip().split()
        if len(cron_parts) != 5:
            logger.error(
                f"无效的 cron 表达式: {cron_expression} (应为5段: 分 时 日 月 周)"
            )
            return

        minute, hour, day, month, day_of_week = cron_parts

        # 注册定时任务
        self._scheduler.add_job(
            func=self._run_scan,
            trigger=CronTrigger(
                minute=minute,
                hour=hour,
                day=day,
                month=month,
                day_of_week=day_of_week,
            ),
            id="file_scan_cron",
            name="文件扫描定时任务",
            replace_existing=True,
        )

        self._scheduler.start()
        self._started = True

        logger.info(
            f"文件扫描调度器已启动 (cron={cron_expression}, "
            f"datasource={self._datasource}, database={self._database})"
        )

    def stop(self) -> None:
        """停止调度器"""
        if not self._started:
            logger.warning("文件扫描调度器未在运行中")
            return

        self._scheduler.shutdown(wait=False)
        self._started = False
        logger.info("文件扫描调度器已停止")

    def _run_scan(self) -> None:
        """
        定时任务回调：执行文件扫描

        由 APScheduler 在 cron 指定时间调用。
        """
        logger.info("定时扫描任务触发")
        try:
            result = self._scanner.scan_directory()
            logger.info(
                f"定时扫描完成: status={result.status}, total={result.total_scanned}, "
                f"new={result.new_records}, updated={result.updated_records}, "
                f"deleted_dedup={result.deleted_duplicates}, "
                f"skipped={result.skipped_unchanged}, errors={result.errors}"
            )
        except Exception as e:
            logger.error(f"定时扫描任务异常: {e}")

    def trigger_manual_scan(self, scan_dirs: list | None = None) -> dict:
        """
        手动触发一次扫描

        Args:
            scan_dirs: 可选的扫描目录列表，为空则使用配置中的目录

        Returns:
            扫描结果字典
        """
        logger.info("手动触发文件扫描")
        try:
            result = self._scanner.scan_directory(scan_dirs=scan_dirs)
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
        except Exception as e:
            logger.error(f"手动扫描异常: {e}")
            return {"status": "error", "message": str(e)}

    @property
    def is_running(self) -> bool:
        """调度器是否正在运行"""
        return self._started

    def get_job_info(self) -> dict | None:
        """
        获取定时任务信息

        Returns:
            任务信息字典，无任务则返回 None
        """
        job = self._scheduler.get_job("file_scan_cron")
        if job is None:
            return None

        return {
            "id": job.id,
            "name": job.name,
            "next_run_time": str(job.next_run_time) if job.next_run_time else None,
            "trigger": str(job.trigger),
        }
