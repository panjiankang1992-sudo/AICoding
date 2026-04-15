"""
MySQL MCP 工具

提供 MySQL 数据库操作的 MCP 工具接口
支持 stdio 和 streamable-http 两种传输方式
"""

from typing import Optional, Dict, Any
from fastmcp import FastMCP

from src.services.mysql.mysql_operations import MySQLOperations
from src.core.logger import logger

# 创建 FastMCP 实例
mcp = FastMCP("MySQL Tools")

# 创建操作实例
_mysql_ops = MySQLOperations()


def get_mcp_app():
    """获取 MCP ASGI 应用（用于 HTTP 托管）"""
    return mcp.http_app


@mcp.tool()
def mysql_list_tables(
    datasource: Optional[str] = "default", database: Optional[str] = None
) -> Dict[str, Any]:
    """
    列出 MySQL 数据库中的所有表

    Args:
        datasource: 数据源名称，默认 "default"
        database: 数据库名称

    Returns:
        包含表列表的响应
    """
    try:
        logger.info(
            f"mysql_list_tables called: datasource={datasource}, database={database}"
        )
        return _mysql_ops.list_tables(datasource=datasource, database=database)
    except Exception as e:
        logger.error(f"mysql_list_tables error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_get_table_details(
    table_name: str,
    datasource: Optional[str] = "default",
    database: Optional[str] = None,
) -> Dict[str, Any]:
    """
    获取 MySQL 表的详细结构信息

    Args:
        table_name: 表名
        datasource: 数据源名称
        database: 数据库名称

    Returns:
        包含表结构的响应
    """
    try:
        logger.info(f"mysql_get_table_details called: table_name={table_name}")
        return _mysql_ops.get_table_details(
            table_name=table_name, datasource=datasource, database=database
        )
    except Exception as e:
        logger.error(f"mysql_get_table_details error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_execute_query(
    query: str,
    datasource: Optional[str] = "default",
    limit: Optional[int] = 5000,
    offset: int = 0,
) -> Dict[str, Any]:
    """
    执行 MySQL SELECT 查询

    Args:
        query: SQL 查询语句
        datasource: 数据源名称
        limit: 结果限制
        offset: 偏移量

    Returns:
        查询结果
    """
    try:
        logger.info(f"mysql_execute_query called: query={query[:100]}...")
        return _mysql_ops.execute_query(
            query=query, datasource=datasource, limit=limit, offset=offset
        )
    except Exception as e:
        logger.error(f"mysql_execute_query error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_execute_dml(
    statement: str,
    datasource: Optional[str] = "default",
    confirm_destructive: bool = False,
) -> Dict[str, Any]:
    """
    执行 MySQL DML 语句 (INSERT/UPDATE/DELETE)

    Args:
        statement: DML 语句
        datasource: 数据源名称
        confirm_destructive: 确认破坏性操作

    Returns:
        执行结果
    """
    try:
        logger.info(f"mysql_execute_dml called: statement={statement[:100]}...")
        return _mysql_ops.execute_dml(
            statement=statement,
            datasource=datasource,
            confirm_destructive=confirm_destructive,
        )
    except Exception as e:
        logger.error(f"mysql_execute_dml error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_execute_ddl(
    statement: str, datasource: Optional[str] = "default"
) -> Dict[str, Any]:
    """
    执行 MySQL DDL 语句 (CREATE/ALTER/DROP/TRUNCATE)

    Args:
        statement: DDL 语句
        datasource: 数据源名称

    Returns:
        执行结果
    """
    try:
        logger.info(f"mysql_execute_ddl called: statement={statement[:100]}...")
        return _mysql_ops.execute_ddl(statement=statement, datasource=datasource)
    except Exception as e:
        logger.error(f"mysql_execute_ddl error: {str(e)}")
        return {"success": False, "error": str(e), "data": None}
