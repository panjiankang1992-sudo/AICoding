"""
文件扫描服务

核心扫描逻辑：递归扫描目录，按路径优先+MD5全局查重，
新增文件记录到数据库，重复文件从磁盘永久删除。
"""
from __future__ import annotations

import os
import threading
from pathlib import Path


from src.core.config import Config
from src.core.logger import logger
from src.core.platform import get_scan_dirs_for_platform
from src.domain.entities import ScanResult, ErrorDetail
from src.repositories.file_record_repo import FileRecordRepository
from src.services.file_scanner.deduplicator import Deduplicator
from src.utils.md5_helper import calculate_file_md5


class ScannerService:
    """
    文件扫描服务

    递归扫描配置目录中的文件，通过路径优先+MD5全局查重的逻辑
    判断文件是否已存在，新增文件记录到数据库，重复文件从磁盘删除。

    线程安全：使用 Lock 防止并发扫描。
    """

    # 类级别锁，防止同一时间有多个扫描任务运行
    _scan_lock = threading.Lock()
    _is_scanning = False

    def __init__(self, datasource: str = "default", database: str | None = None):
        """
        初始化扫描服务

        Args:
            datasource: MySQL 数据源名称
            database: 数据库名称
        """
        self._datasource = datasource
        self._database = database
        self._repo = FileRecordRepository(datasource=datasource, database=database)
        self._deduplicator = Deduplicator(
            repo=self._repo, datasource=datasource, database=database
        )

        # 从配置读取扫描目录，自动适配当前平台（Windows 路径转换为 WSL 路径）
        raw_scan_dirs: list[str] = Config.get("file_scanner.scan_dirs", [])
        if isinstance(raw_scan_dirs, str):
            raw_scan_dirs = [raw_scan_dirs]
        self._scan_dirs: list[str] = get_scan_dirs_for_platform(raw_scan_dirs)

        # 延迟建表：不在 __init__ 中建表，改为首次扫描时自动建表
        # 避免配置验证未通过时就执行 DDL 操作
        self._table_ensured = False

    def scan_directory(self, scan_dirs: list[str | None] = None) -> ScanResult:
        """
        扫描目录

        执行三阶段扫描流程：
        1. 路径检查：数据库中已存在且未变化的文件 → 跳过
        2. 变更检测：已存在但文件大小/修改时间变化的 → 重新计算MD5并更新
        3. MD5查重：路径未记录的文件，计算MD5后全局查重

        Args:
            scan_dirs: 指定扫描目录列表，为空则使用配置文件中的目录

        Returns:
            ScanResult 扫描结果
        """
        # 防止并发扫描
        if not ScannerService._scan_lock.acquire(blocking=False):
            logger.warning("扫描任务正在执行中，跳过本次触发")
            return ScanResult(
                status="running",
                message="扫描任务正在执行中，请稍后重试",
            )

        try:
            ScannerService._is_scanning = True
            return self._do_scan(scan_dirs)
        finally:
            ScannerService._is_scanning = False
            ScannerService._scan_lock.release()

    def _do_scan(self, scan_dirs: list[str | None] = None) -> ScanResult:
        """
        执行扫描逻辑

        Args:
            scan_dirs: 指定扫描目录列表

        Returns:
            ScanResult 扫描结果
        """
        # 确定扫描目录
        dirs_to_scan = scan_dirs if scan_dirs else self._scan_dirs

        if not dirs_to_scan:
            logger.warning("未配置扫描目录")
            return ScanResult(
                status="skipped",
                message="未配置扫描目录",
            )

        # 确保数据库表存在（延迟建表，仅在首次扫描时执行）
        if not self._table_ensured:
            try:
                self._repo.create_table()
                logger.info(
                    f"file_record 表就绪 (datasource={self._datasource}, database={self._database})"
                )
                self._table_ensured = True
            except Exception as e:
                logger.error(f"建表失败，扫描无法继续: {e}")
                return ScanResult(
                    status="error",
                    message=f"数据库表初始化失败: {e}",
                )

        result = ScanResult(status="completed")

        for scan_dir in dirs_to_scan:
            dir_path = Path(scan_dir)

            if not dir_path.exists():
                logger.warning(f"扫描目录不存在: {scan_dir}")
                result.errors += 1
                result.error_details.append(
                    ErrorDetail(
                        file_path=scan_dir,
                        error_message=f"目录不存在: {scan_dir}",
                    )
                )
                continue

            if not dir_path.is_dir():
                logger.warning(f"路径不是目录: {scan_dir}")
                result.errors += 1
                result.error_details.append(
                    ErrorDetail(
                        file_path=scan_dir,
                        error_message=f"路径不是目录: {scan_dir}",
                    )
                )
                continue

            logger.info(f"开始扫描目录: {scan_dir}")
            self._scan_single_directory(dir_path, result)

        logger.info(
            f"扫描完成: 总计={result.total_scanned}, 新增={result.new_records}, "
            f"更新={result.updated_records}, 删除重复={result.deleted_duplicates}, "
            f"跳过={result.skipped_unchanged}, 错误={result.errors}"
        )

        return result

    def _scan_single_directory(self, dir_path: Path, result: ScanResult) -> None:
        """
        扫描单个目录

        使用 pathlib.Path.rglob() 递归查找所有文件，跳过符号链接。

        Args:
            dir_path: 要扫描的目录路径
            result: 扫描结果对象（原地修改）
        """
        for file_path in dir_path.rglob("*"):
            # 跳过目录和符号链接
            if file_path.is_dir():
                continue

            if file_path.is_symlink():
                logger.debug(f"跳过符号链接: {file_path}")
                continue

            if not file_path.is_file():
                continue

            result.total_scanned += 1

            try:
                self._process_file(file_path, result)
            except Exception as e:
                logger.error(f"处理文件时发生错误: {file_path} - {e}")
                result.errors += 1
                result.error_details.append(
                    ErrorDetail(
                        file_path=str(file_path),
                        error_message=str(e),
                    )
                )

    def _process_file(self, file_path: Path, result: ScanResult) -> None:
        """
        处理单个文件的三阶段扫描逻辑

        阶段1 - 路径检查：
            查询DB中file_path是否存在
            → 存在且文件未变化 → 跳过(SKIP)
            → 存在但文件已变化 → 重新计算MD5，更新记录(UPDATE)

        阶段2 - MD5查重(仅对路径未记录的文件):
            计算文件MD5
            → DB中存在同MD5 → 永久删除物理文件(DELETE)

        阶段3 - 新增记录:
            路径和MD5均不存在 → 新增记录到DB(INSERT)

        Args:
            file_path: 文件路径
            result: 扫描结果对象（原地修改）
        """
        str_path = str(file_path)
        file_name = file_path.name
        file_size = file_path.stat().st_size

        # 阶段1：路径检查
        existing_record = self._repo.find_by_path(str_path)

        if existing_record:
            # 文件已存在于数据库
            existing_size = existing_record.get("file_size", 0)

            # 判断文件是否发生变化
            if existing_size == file_size:
                # 文件大小未变，视为未变化，跳过
                logger.debug(f"文件未变化，跳过: {str_path}")
                result.skipped_unchanged += 1
                return
            else:
                # 文件大小已变化，重新计算MD5并更新记录
                md5 = calculate_file_md5(file_path)
                if md5 is None:
                    logger.warning(f"无法计算MD5，跳过更新: {str_path}")
                    result.errors += 1
                    result.error_details.append(
                        ErrorDetail(
                            file_path=str_path,
                            error_message="无法计算MD5哈希值",
                        )
                    )
                    return

                record_id = existing_record.get("id")
                update_result = self._repo.update_record(
                    record_id=record_id,
                    file_size=file_size,
                    md5=md5,
                )

                if update_result.get("success"):
                    logger.info(f"文件已更新: {str_path} (id={record_id})")
                    result.updated_records += 1
                else:
                    logger.error(
                        f"更新文件记录失败: {str_path} - {update_result.get('error')}"
                    )
                    result.errors += 1
                return

        # 阶段2和3：路径未记录，计算MD5
        md5 = calculate_file_md5(file_path)
        if md5 is None:
            logger.warning(f"无法计算MD5，跳过文件: {str_path}")
            result.errors += 1
            result.error_details.append(
                ErrorDetail(
                    file_path=str_path,
                    error_message="无法计算MD5哈希值",
                )
            )
            return

        # MD5查重（仅记录，不删除）
        # TODO: 后续开发新接口统一通过MD5判断重复和执行对应操作
        duplicate_info = self._deduplicator.find_duplicate_by_md5(md5)
        if duplicate_info:
            # 发现重复，仅记录日志，不删除文件
            orig_path = duplicate_info.get("file_path", "unknown")
            logger.info(
                f"发现重复文件（仅记录）: {str_path} (MD5={md5}, 已有记录={orig_path})"
            )
            # 不再删除文件，仅记录为重复
            # result.deleted_duplicates += 1
            # 不插入记录，因为是重复的
            return

        # 阶段3：新增记录
        insert_result = self._repo.insert_record(
            file_name=file_name,
            file_path=str_path,
            file_size=file_size,
            md5=md5,
            tags="",
        )

        if insert_result.get("success"):
            logger.info(f"新增文件记录: {file_name} ({md5})")
            result.new_records += 1
        else:
            logger.error(f"新增文件记录失败: {str_path} - {insert_result.get('error')}")
            result.errors += 1

    def is_scanning(self) -> bool:
        """
        检查是否有扫描任务正在执行

        Returns:
            是否正在扫描
        """
        return ScannerService._is_scanning
