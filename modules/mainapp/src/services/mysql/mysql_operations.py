from __future__ import annotations

"""
MySQL Operations

提供 MySQL 数据库的查询、数据操作和结构操作接口
"""

import re
import time
from typing import Any
from dataclasses import dataclass
from datetime import datetime

from src.core.config import Config
from src.core.logger import logger
from src.services.mysql.connection_manager import ConnectionManager
from src.services.mysql.exceptions import (
    QueryError,
    ValidationError,
)


@dataclass
class TableInfo:
    """表信息"""

    table_name: str
    table_type: str
    engine: str
    rows: int
    create_time: datetime
    update_time: datetime


@dataclass
class ColumnInfo:
    """列信息"""

    column_name: str
    column_type: str
    is_nullable: str
    column_default: str
    extra: str
    column_comment: str
    ordinal_position: int


@dataclass
class QueryResult:
    """查询结果"""

    rows: list[dict[str, Any]]
    row_count: int
    column_names: list[str]
    column_types: dict[str, str]
    execution_time: float


class MySQLOperations:
    """MySQL 数据库操作类"""

    def __init__(self) -> None:
        """初始化 MySQL 操作"""
        self.connection_manager = ConnectionManager()
        self.default_limit: int = Config.get("mysql.query_default_limit", 5000)
        self.max_retries: int = Config.get("mysql.max_retries", 3)
        self.retry_delay: int = Config.get("mysql.retry_delay", 1)

    def _validate_table_name(self, table_name: str) -> bool:
        """验证表名是否合法"""
        if not table_name or not isinstance(table_name, str):
            return False
        pattern = r"^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)?$"
        return bool(re.match(pattern, table_name))

    def _validate_database_name(self, database_name: str) -> bool:
        """验证数据库名是否合法"""
        if not database_name or not isinstance(database_name, str):
            return False
        pattern = r"^[a-zA-Z_][a-zA-Z0-9_]*$"
        return bool(re.match(pattern, database_name))

    def _is_select_query(self, query: str) -> bool:
        """检查是否为 SELECT 查询"""
        return query.strip().upper().startswith("SELECT")

    def _is_destructive_operation(self, query: str) -> bool:
        """检查是否为破坏性操作"""
        query_upper = query.strip().upper()

        if query_upper.startswith("DROP"):
            return True
        if query_upper.startswith("DELETE") and "WHERE" not in query_upper:
            return True
        if query_upper.startswith("TRUNCATE"):
            return True
        return False

    def _add_limit_if_missing(self, query: str, limit: int) -> str:
        """如果 SELECT 查询没有 LIMIT，则添加 LIMIT 子句"""
        if not self._is_select_query(query):
            return query

        query_upper = query.upper()
        if "LIMIT" not in query_upper:
            if "ORDER BY" in query_upper:
                pattern = re.compile(r"ORDER BY.*", re.IGNORECASE)
                match = pattern.search(query)
                if match:
                    order_by_part = match.group()
                    limit_part = f"{order_by_part} LIMIT {limit}"
                    return query[: match.start()] + limit_part
            return query + f" LIMIT {limit}"

        return query

    def list_tables(
        self, datasource: str = "default", database: str | None = None
    ) -> dict[str, Any]:
        """
        列出指定数据库中的所有表

        Args:
            datasource: 数据源名称
            database: 数据库名称

        Returns:
            包含表列表的字典
        """
        connection = None
        cursor = None
        start_time = time.time()

        try:
            connection = self.connection_manager.get_connection(datasource)
            cursor = connection.cursor(dictionary=True)

            if database:
                if not self._validate_database_name(database):
                    raise ValidationError(f"无效的数据库名称: {database}")
                cursor.execute(f"USE `{database}`")

            cursor.execute("""
                SELECT
                    TABLE_NAME as table_name,
                    TABLE_TYPE as table_type,
                    ENGINE as engine,
                    TABLE_ROWS as `rows`,
                    CREATE_TIME as create_time,
                    UPDATE_TIME as update_time
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_SCHEMA = DATABASE()
                ORDER BY TABLE_NAME
            """)

            tables = cursor.fetchall()
            execution_time = time.time() - start_time

            # 转换 datetime 对象为字符串
            for table in tables:
                if table.get("create_time"):
                    table["create_time"] = str(table["create_time"])
                if table.get("update_time"):
                    table["update_time"] = str(table["update_time"])

            logger.info("列出表成功: %d 个表, 耗时 %.3fs", len(tables), execution_time)

            return {
                "success": True,
                "data": {
                    "tables": tables,
                    "count": len(tables),
                    "database": database or (connection.database if connection else None),
                },
                "metadata": {
                    "datasource": datasource,
                    "database": database or (connection.database if connection else None),
                },
            }

        except Exception as e:
            logger.error("列出表失败: %s", str(e))
            return {"success": False, "error": str(e), "data": None}
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def get_table_details(
        self,
        table_name: str,
        datasource: str = "default",
        database: str | None = None,
    ) -> dict[str, Any]:
        """
        获取表的详细结构信息

        Args:
            table_name: 表名
            datasource: 数据源名称
            database: 数据库名称

        Returns:
            包含表结构的字典
        """
        if not self._validate_table_name(table_name):
            raise ValidationError(f"无效的表名: {table_name}")

        connection = None
        cursor = None

        try:
            connection = self.connection_manager.get_connection(datasource)
            cursor = connection.cursor(dictionary=True)

            if database:
                if not self._validate_database_name(database):
                    raise ValidationError(f"无效的数据库名称: {database}")
                cursor.execute(f"USE `{database}`")

            db_name: str = database or connection.database
            if not db_name:
                raise ValidationError("未指定数据库且连接未设置默认数据库")

            # 获取列信息
            cursor.execute(f"""
                SELECT
                    COLUMN_NAME as column_name,
                    COLUMN_TYPE as column_type,
                    IS_NULLABLE as is_nullable,
                    COLUMN_DEFAULT as column_default,
                    EXTRA as extra,
                    COLUMN_COMMENT as column_comment,
                    ORDINAL_POSITION as ordinal_position
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = '{db_name}'
                AND TABLE_NAME = '{table_name}'
                ORDER BY ORDINAL_POSITION
            """)
            columns = cursor.fetchall()

            # 获取索引信息
            cursor.execute(f"""
                SELECT
                    INDEX_NAME as index_name,
                    COLUMN_NAME as column_name,
                    NON_UNIQUE as non_unique,
                    INDEX_TYPE as index_type,
                    SEQ_IN_INDEX as seq_in_index
                FROM INFORMATION_SCHEMA.STATISTICS
                WHERE TABLE_SCHEMA = '{db_name}'
                AND TABLE_NAME = '{table_name}'
                ORDER BY INDEX_NAME, SEQ_IN_INDEX
            """)
            indexes = cursor.fetchall()

            logger.info(
                "获取表详情成功: %s, %d 列, %d 索引",
                table_name,
                len(columns),
                len(indexes),
            )

            return {
                "success": True,
                "data": {
                    "table_name": table_name,
                    "columns": columns,
                    "indexes": indexes,
                    "database": db_name,
                },
            }

        except ValidationError:
            raise
        except Exception as e:
            logger.error("获取表详情失败 [%s]: %s", table_name, str(e))
            return {"success": False, "error": str(e), "data": None}
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def execute_query(
        self,
        query: str,
        datasource: str = "default",
        limit: int | None = None,
        offset: int = 0,
    ) -> dict[str, Any]:
        """
        执行 SELECT 查询

        Args:
            query: SQL 查询语句
            datasource: 数据源名称
            limit: 结果限制
            offset: 偏移量

        Returns:
            查询结果字典
        """
        start_time = time.time()
        connection = None
        cursor = None

        try:
            connection = self.connection_manager.get_connection(datasource)
            cursor = connection.cursor(dictionary=True)

            # 添加 LIMIT
            actual_limit: int = limit if limit is not None else self.default_limit
            query = self._add_limit_if_missing(query, actual_limit)

            # 添加 OFFSET
            if offset > 0 and "OFFSET" not in query.upper():
                query = query + f" OFFSET {offset}"

            logger.info("执行查询: %s...", query[:200])
            cursor.execute(query)

            rows = cursor.fetchall()
            column_names: list[str] = list(cursor.column_names) if cursor.description else []
            execution_time = time.time() - start_time

            # 获取列类型
            column_types: dict[str, str] = {}
            if cursor.description:
                for desc in cursor.description:
                    column_types[desc[0]] = (
                        desc[1].__name__
                        if hasattr(desc[1], "__name__")
                        else str(desc[1])
                    )

            logger.info("查询执行成功: %d 行, 耗时 %.3fs", len(rows), execution_time)

            return {
                "success": True,
                "data": {
                    "rows": rows,
                    "row_count": len(rows),
                    "column_names": column_names,
                    "column_types": column_types,
                    "execution_time": execution_time,
                },
            }

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error("查询执行失败: %s", str(e))
            return {"success": False, "error": f"QueryError: {str(e)}", "data": None}
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def execute_dml(
        self,
        statement: str,
        datasource: str = "default",
        confirm_destructive: bool = False,
    ) -> dict[str, Any]:
        """
        执行 DML 语句 (INSERT/UPDATE/DELETE)

        Args:
            statement: DML 语句
            datasource: 数据源名称
            confirm_destructive: 确认破坏性操作

        Returns:
            执行结果字典
        """
        if self._is_destructive_operation(statement) and not confirm_destructive:
            return {
                "success": False,
                "error": "ValidationError: 检测到可能的破坏性操作，请设置 confirm_destructive=True 确认",
                "data": None,
            }

        start_time = time.time()
        connection = None
        cursor = None

        try:
            connection = self.connection_manager.get_connection(datasource)
            cursor = connection.cursor()

            statement_upper = statement.strip().upper()
            operation_type = "UNKNOWN"
            if statement_upper.startswith("INSERT"):
                operation_type = "INSERT"
            elif statement_upper.startswith("UPDATE"):
                operation_type = "UPDATE"
            elif statement_upper.startswith("DELETE"):
                operation_type = "DELETE"

            logger.info("执行 DML: %s...", statement[:200])
            cursor.execute(statement)
            connection.commit()

            row_count = cursor.rowcount
            last_insert_id: int | None = cursor.lastrowid if operation_type == "INSERT" else None
            execution_time = time.time() - start_time

            logger.info(
                "DML 执行成功: %s, %d 行受影响, 耗时 %.3fs",
                operation_type,
                row_count,
                execution_time,
            )

            return {
                "success": True,
                "data": {
                    "row_count": row_count,
                    "last_insert_id": last_insert_id,
                    "execution_time": execution_time,
                    "operation_type": operation_type,
                },
            }

        except Exception as e:
            if connection:
                connection.rollback()
            logger.error("DML 执行失败: %s", str(e))
            return {"success": False, "error": str(e), "data": None}
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def execute_ddl(
        self, statement: str, datasource: str = "default"
    ) -> dict[str, Any]:
        """
        执行 DDL 语句 (CREATE/ALTER/DROP/TRUNCATE)

        Args:
            statement: DDL 语句
            datasource: 数据源名称

        Returns:
            执行结果字典
        """
        start_time = time.time()
        connection = None
        cursor = None

        try:
            connection = self.connection_manager.get_connection(datasource)
            cursor = connection.cursor()

            logger.info("执行 DDL: %s...", statement[:200])
            cursor.execute(statement)
            connection.commit()

            execution_time = time.time() - start_time

            logger.info("DDL 执行成功, 耗时 %.3fs", execution_time)

            return {
                "success": True,
                "data": {"execution_time": execution_time, "message": "DDL 执行成功"},
            }

        except Exception as e:
            if connection:
                connection.rollback()
            logger.error("DDL 执行失败: %s", str(e))
            return {"success": False, "error": str(e), "data": None}
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def execute_query_safe(
        self,
        query: str,
        params: tuple[Any, ...] = (),
        datasource: str = "default",
        limit: int | None = None,
        offset: int = 0,
    ) -> dict[str, Any]:
        """
        执行参数化 SELECT 查询（防SQL注入）

        使用参数化查询，安全处理特殊字符（如Windows路径中的反斜杠）

        Args:
            query: SQL 查询语句，使用 %s 作为参数占位符
            params: 查询参数元组
            datasource: 数据源名称
            limit: 结果限制
            offset: 偏移量

        Returns:
            查询结果字典
        """
        start_time = time.time()
        connection = None
        cursor = None

        try:
            connection = self.connection_manager.get_connection(datasource)
            cursor = connection.cursor(dictionary=True)

            # 添加 LIMIT
            actual_limit: int = limit if limit is not None else self.default_limit
            query = self._add_limit_if_missing(query, actual_limit)

            # 添加 OFFSET
            if offset > 0 and "OFFSET" not in query.upper():
                query = query + f" OFFSET {offset}"

            logger.info("执行参数化查询: %s...", query[:200])
            cursor.execute(query, params)

            rows = cursor.fetchall()
            column_names: list[str] = list(cursor.column_names) if cursor.description else []
            execution_time = time.time() - start_time

            # 获取列类型
            column_types: dict[str, str] = {}
            if cursor.description:
                for desc in cursor.description:
                    column_types[desc[0]] = (
                        desc[1].__name__
                        if hasattr(desc[1], "__name__")
                        else str(desc[1])
                    )

            logger.info(
                "参数化查询执行成功: %d 行, 耗时 %.3fs",
                len(rows),
                execution_time,
            )

            return {
                "success": True,
                "data": {
                    "rows": rows,
                    "row_count": len(rows),
                    "column_names": column_names,
                    "column_types": column_types,
                    "execution_time": execution_time,
                },
            }

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error("参数化查询执行失败: %s", str(e))
            return {"success": False, "error": f"QueryError: {str(e)}", "data": None}
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def execute_dml_safe(
        self,
        statement: str,
        params: tuple[Any, ...] = (),
        datasource: str = "default",
    ) -> dict[str, Any]:
        """
        执行参数化 DML 语句（防SQL注入）

        使用参数化查询，安全处理特殊字符（如Windows路径中的反斜杠）

        Args:
            statement: DML 语句，使用 %s 作为参数占位符
            params: 参数元组
            datasource: 数据源名称

        Returns:
            执行结果字典
        """
        start_time = time.time()
        connection = None
        cursor = None

        try:
            connection = self.connection_manager.get_connection(datasource)
            cursor = connection.cursor()

            statement_upper = statement.strip().upper()
            operation_type = "UNKNOWN"
            if statement_upper.startswith("INSERT"):
                operation_type = "INSERT"
            elif statement_upper.startswith("UPDATE"):
                operation_type = "UPDATE"
            elif statement_upper.startswith("DELETE"):
                operation_type = "DELETE"

            logger.info("执行参数化 DML: %s...", statement[:200])
            cursor.execute(statement, params)
            connection.commit()

            row_count = cursor.rowcount
            last_insert_id: int | None = cursor.lastrowid if operation_type == "INSERT" else None
            execution_time = time.time() - start_time

            logger.info(
                "参数化 DML 执行成功: %s, %d 行受影响, 耗时 %.3fs",
                operation_type,
                row_count,
                execution_time,
            )

            return {
                "success": True,
                "data": {
                    "row_count": row_count,
                    "last_insert_id": last_insert_id,
                    "execution_time": execution_time,
                    "operation_type": operation_type,
                },
            }

        except Exception as e:
            if connection:
                connection.rollback()
            logger.error("参数化 DML 执行失败: %s", str(e))
            return {"success": False, "error": str(e), "data": None}
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()