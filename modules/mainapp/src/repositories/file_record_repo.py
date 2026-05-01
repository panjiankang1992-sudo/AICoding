"""
文件记录数据访问层

提供 file_record 表的 CRUD 操作，复用已有的 MySQL 操作类
"""
from __future__ import annotations

from typing import Any

from src.core.logger import logger
from src.services.mysql.mysql_operations import MySQLOperations


class FileRecordRepository:
    """
    文件记录仓储类

    封装对 file_record 表的数据库操作
    """

    def __init__(self, datasource: str = "default", database: str | None = None):
        """
        初始化文件记录仓储

        Args:
            datasource: MySQL 数据源名称
            database: 数据库名称
        """
        self._mysql_ops = MySQLOperations()
        self._datasource = datasource
        self._database = database

    def _get_db_name(self) -> str | None:
        """获取数据库名称"""
        return self._database

    def _handle_db_error(self, operation: str, error: Exception) -> dict[str, Any]:
        """
        统一处理数据库错误

        Args:
            operation: 操作描述
            error: 异常对象

        Returns:
            标准错误响应字典
        """
        logger.error(f"数据库操作失败 [{operation}]: {error}")
        return {"success": False, "error": str(error), "data": None}

    def create_table(self) -> dict[str, Any]:
        """
        创建 file_record 表（如果不存在）

        Returns:
            操作结果
        """
        from src.services.file_scanner.schema import get_create_table_sql

        ddl_sql = get_create_table_sql()
        logger.info("创建 file_record 表")

        try:
            return self._mysql_ops.execute_ddl(
                statement=ddl_sql, datasource=self._datasource
            )
        except Exception as e:
            return self._handle_db_error("create_table", e)

    def insert_record(
        self,
        file_name: str,
        file_path: str,
        file_size: int,
        md5: str,
        tags: str = "",
    ) -> dict[str, Any]:
        """
        插入新的文件记录（使用参数化查询防止SQL注入和路径转义问题）

        Args:
            file_name: 文件名
            file_path: 文件完整路径
            file_size: 文件大小（字节）
            md5: MD5 哈希值
            tags: 标签（预留）

        Returns:
            操作结果
        """
        sql = (
            "INSERT INTO file_record (file_name, file_path, file_size, md5, tags) "
            "VALUES (%s, %s, %s, %s, %s)"
        )
        params = (file_name, file_path, file_size, md5, tags)
        logger.info(f"插入文件记录: {file_path}")

        try:
            return self._mysql_ops.execute_dml_safe(
                statement=sql, params=params, datasource=self._datasource
            )
        except Exception as e:
            return self._handle_db_error("insert_record", e)

    def update_record(
        self,
        record_id: int,
        file_size: int,
        md5: str,
    ) -> dict[str, Any]:
        """
        更新文件记录（使用参数化查询，文件内容变更时）

        Args:
            record_id: 记录ID
            file_size: 新的文件大小
            md5: 新的MD5哈希值

        Returns:
            操作结果
        """
        sql = "UPDATE file_record SET file_size = %s, md5 = %s WHERE id = %s"
        params = (file_size, md5, record_id)
        logger.info(f"更新文件记录: id={record_id}")

        try:
            return self._mysql_ops.execute_dml_safe(
                statement=sql, params=params, datasource=self._datasource
            )
        except Exception as e:
            return self._handle_db_error("update_record", e)

    def update_tags(self, record_id: int, tags: str) -> dict[str, Any]:
        """
        更新文件记录的标签字段

        Args:
            record_id: 记录ID
            tags: 标签（逗号分隔格式）

        Returns:
            操作结果
        """
        sql = "UPDATE file_record SET tags = %s, updated_at = NOW() WHERE id = %s"
        params = (tags, record_id)
        logger.info(f"更新文件标签: id={record_id}, tags={tags}")

        try:
            return self._mysql_ops.execute_dml_safe(
                statement=sql, params=params, datasource=self._datasource
            )
        except Exception as e:
            return self._handle_db_error("update_tags", e)

    def find_by_path(self, file_path: str) -> dict[str, Any] | None:
        """
        根据文件路径查找记录（使用参数化查询）

        Args:
            file_path: 文件完整路径

        Returns:
            记录字典，未找到返回 None
        """
        sql = "SELECT * FROM file_record WHERE file_path = %s LIMIT 1"
        params = (file_path,)

        try:
            result = self._mysql_ops.execute_query_safe(
                query=sql, params=params, datasource=self._datasource, limit=1
            )

            if result.get("success") and result.get("data", {}).get("rows"):
                return result["data"]["rows"][0]
            return None
        except Exception as e:
            logger.error(f"查询文件路径失败: {file_path} - {e}")
            return None

    def find_by_md5(self, md5: str) -> dict[str, Any] | None:
        """
        根据 MD5 哈希值查找记录（用于去重判断，使用参数化查询）

        Args:
            md5: MD5 哈希值

        Returns:
            记录字典，未找到返回 None
        """
        sql = "SELECT * FROM file_record WHERE md5 = %s LIMIT 1"
        params = (md5,)

        try:
            result = self._mysql_ops.execute_query_safe(
                query=sql, params=params, datasource=self._datasource, limit=1
            )

            if result.get("success") and result.get("data", {}).get("rows"):
                return result["data"]["rows"][0]
            return None
        except Exception as e:
            logger.error(f"查询MD5失败: {md5} - {e}")
            return None

    def find_by_keyword_paginated(
        self,
        keyword: str = "",
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """
        关键词分页查询文件记录（使用参数化查询）

        Args:
            keyword: 文件名关键词（空字符串表示不筛选）
            page: 页码（从1开始）
            page_size: 每页记录数

        Returns:
            包含 records, total, page, page_size 的结果字典
        """
        offset = (page - 1) * page_size

        try:
            if keyword:
                count_sql = (
                    "SELECT COUNT(*) as total FROM file_record WHERE file_name LIKE %s"
                )
                count_params = (f"%{keyword}%",)
                data_sql = (
                    "SELECT * FROM file_record WHERE file_name LIKE %s "
                    "ORDER BY id DESC LIMIT %s OFFSET %s"
                )
                data_params = (f"%{keyword}%", page_size, offset)
            else:
                count_sql = "SELECT COUNT(*) as total FROM file_record"
                count_params = ()
                data_sql = (
                    "SELECT * FROM file_record ORDER BY id DESC LIMIT %s OFFSET %s"
                )
                data_params = (page_size, offset)

            # 查询总数
            count_result = self._mysql_ops.execute_query_safe(
                query=count_sql,
                params=count_params,
                datasource=self._datasource,
                limit=1,
            )

            total = 0
            if count_result.get("success") and count_result.get("data", {}).get("rows"):
                total = count_result["data"]["rows"][0].get("total", 0)

            # 查询分页数据
            data_result = self._mysql_ops.execute_query_safe(
                query=data_sql,
                params=data_params,
                datasource=self._datasource,
                limit=page_size,
            )

            records = []
            if data_result.get("success") and data_result.get("data", {}).get("rows"):
                records = data_result["data"]["rows"]

            return {
                "success": True,
                "data": {
                    "records": records,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                },
            }
        except Exception as e:
            return self._handle_db_error("find_by_keyword_paginated", e)

    def find_by_id(self, file_id: int) -> dict[str, Any] | None:
        """
        根据ID查找文件记录（使用参数化查询）

        Args:
            file_id: 文件记录ID

        Returns:
            记录字典，未找到返回 None
        """
        sql = "SELECT * FROM file_record WHERE id = %s LIMIT 1"
        params = (file_id,)

        try:
            result = self._mysql_ops.execute_query_safe(
                query=sql, params=params, datasource=self._datasource, limit=1
            )

            if result.get("success") and result.get("data", {}).get("rows"):
                return result["data"]["rows"][0]
            return None
        except Exception as e:
            logger.error(f"查询文件ID失败: id={file_id} - {e}")
            return None

    def find_by_tags_empty(self, page: int = 1, page_size: int = 50) -> dict[str, Any]:
        """
        分页查询 tags 为空的文件记录

        Args:
            page: 页码（从1开始）
            page_size: 每页记录数

        Returns:
            包含 records, total, page, page_size 的结果字典
        """
        offset = (page - 1) * page_size

        try:
            # 查询总数
            count_sql = "SELECT COUNT(*) as total FROM file_record WHERE tags = '' OR tags IS NULL"
            count_result = self._mysql_ops.execute_query_safe(
                query=count_sql, datasource=self._datasource, limit=1
            )

            total = 0
            if count_result.get("success") and count_result.get("data", {}).get("rows"):
                total = count_result["data"]["rows"][0].get("total", 0)

            # 查询分页数据
            data_sql = (
                "SELECT * FROM file_record WHERE tags = '' OR tags IS NULL "
                "ORDER BY id ASC LIMIT %s OFFSET %s"
            )
            data_result = self._mysql_ops.execute_query_safe(
                query=data_sql,
                params=(page_size, offset),
                datasource=self._datasource,
                limit=page_size,
            )

            records = []
            if data_result.get("success") and data_result.get("data", {}).get("rows"):
                records = data_result["data"]["rows"]

            return {
                "success": True,
                "data": {
                    "records": records,
                    "total": total,
                    "page": page,
                    "page_size": page_size,
                },
            }
        except Exception as e:
            return self._handle_db_error("find_by_tags_empty", e)

    def count_all(self) -> int:
        """
        统计所有文件记录数量

        Returns:
            记录总数
        """
        sql = "SELECT COUNT(*) as total FROM file_record"

        try:
            result = self._mysql_ops.execute_query_safe(
                query=sql, datasource=self._datasource, limit=1
            )

            if result.get("success") and result.get("data", {}).get("rows"):
                return result["data"]["rows"][0].get("total", 0)
            return 0
        except Exception as e:
            logger.error(f"统计文件记录数量失败: {e}")
            return 0
