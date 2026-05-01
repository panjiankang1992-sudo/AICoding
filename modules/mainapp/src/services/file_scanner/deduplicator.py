"""
文件去重器

通过MD5哈希值判断文件是否重复，重复文件从磁盘永久删除。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from src.core.logger import logger
from src.repositories.file_record_repo import FileRecordRepository


class Deduplicator:
    """
    文件去重器

    在数据库中根据MD5哈希值查询是否已存在相同文件，
    如果存在则判定为重复文件，并永久删除物理文件。
    """

    def __init__(
        self,
        repo: FileRecordRepository,
        datasource: str = "default",
        database: str | None = None,
    ):
        """
        初始化去重器

        Args:
            repo: 文件记录仓储实例
            datasource: MySQL 数据源名称
            database: 数据库名称
        """
        self._repo = repo
        self._datasource = datasource
        self._database = database

    def find_duplicate_by_md5(self, md5: str) -> dict[str, Any] | None:
        """
        根据MD5查找重复文件记录（仅查询，不执行任何删除操作）

        后续将统一通过此方法判断MD5重复，由外部接口决定如何处理。

        Args:
            md5: 文件的MD5哈希值

        Returns:
            数据库中已有的记录（如果存在同MD5），否则返回None
        """
        existing_record = self._repo.find_by_md5(md5)
        if existing_record:
            existing_path = existing_record.get("file_path", "unknown")
            logger.debug(
                f"发现MD5重复记录: MD5={md5}, file_path={existing_path}"
            )
        return existing_record

    def check_and_deduplicate(
        self, file_path: Path, md5: str
    ) -> tuple[bool, dict[str, Any] | None]:
        """
        检查文件是否重复，如果重复则删除物理文件

        ⚠️ DEPRECATED: 此方法已废弃，删除逻辑已移除。
        请使用 find_duplicate_by_md5() 方法查询重复记录，
        后续由外部接口统一决定如何处理重复文件。

        Args:
            file_path: 文件路径
            md5: 文件的MD5哈希值

        Returns:
            (is_duplicate, existing_record):
                is_duplicate - 是否为重复文件
                existing_record - 数据库中已有的记录（如果重复）
        """
        # 降级为仅查询，不再执行删除
        existing_record = self.find_duplicate_by_md5(md5)
        if existing_record is None:
            return False, None

        existing_path = existing_record.get("file_path", "unknown")
        logger.warning(
            f"[DEPRECATED] check_and_deduplicate 被调用，请使用 find_duplicate_by_md5: "
            f"file={file_path}, MD5={md5}, existing_path={existing_path}"
        )
        return True, existing_record
