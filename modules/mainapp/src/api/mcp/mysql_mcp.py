"""
MySQL & DataSource MCP 工具

提供 MySQL 数据库操作和数据源管理的 MCP 工具接口
支持 stdio 和 streamable-http 两种传输方式
"""
from __future__ import annotations

from typing import Any
from fastmcp import FastMCP

from src.services.mysql.mysql_operations import MySQLOperations
from src.services.datasource.datasource_manager import DataSourceManager
from src.core.logger import logger

# 创建 FastMCP 实例
mcp = FastMCP("custom-mysql-mcp")

# 创建操作实例
_mysql_ops = MySQLOperations()
_ds_manager = DataSourceManager()


def get_mcp_app():
    """获取 MCP ASGI 应用（用于 HTTP 托管）"""
    return mcp.http_app


@mcp.tool()
def mysql_list_tables(
    datasource: str, database: str | None = None
) -> dict[str, Any]:
    """
    列出 MySQL 数据库中的所有表

    Args:
        datasource: 数据源名称（必填，如 "default"、"sales_order" 等）
        database: 数据库名称

    Returns:
        包含表列表的响应
    """
    try:
        logger.info("mysql_list_tables called: datasource=%s, database=%s", datasource, database)
        return _mysql_ops.list_tables(datasource=datasource, database=database)
    except Exception as e:
        logger.error("mysql_list_tables error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_get_table_details(
    table_name: str, datasource: str, database: str | None = None
) -> dict[str, Any]:
    """
    获取 MySQL 表的详细结构信息

    Args:
        table_name: 表名
        datasource: 数据源名称（必填，如 "default"、"sales_order" 等）
        database: 数据库名称

    Returns:
        包含表结构的响应
    """
    try:
        logger.info("mysql_get_table_details called: table_name=%s, datasource=%s", table_name, datasource)
        return _mysql_ops.get_table_details(
            table_name=table_name, datasource=datasource, database=database
        )
    except Exception as e:
        logger.error("mysql_get_table_details error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_execute_query(
    query: str, datasource: str, limit: int | None = 5000, offset: int = 0
) -> dict[str, Any]:
    """
    执行 MySQL SELECT 查询

    Args:
        query: SQL 查询语句
        datasource: 数据源名称（必填，如 "default"、"sales_order" 等）
        limit: 结果限制
        offset: 偏移量

    Returns:
        查询结果
    """
    try:
        logger.info("mysql_execute_query called: query=%s..., datasource=%s", query[:100], datasource)
        return _mysql_ops.execute_query(
            query=query, datasource=datasource, limit=limit, offset=offset
        )
    except Exception as e:
        logger.error("mysql_execute_query error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_execute_dml(
    statement: str, datasource: str, confirm_destructive: bool = False
) -> dict[str, Any]:
    """
    执行 MySQL DML 语句 (INSERT/UPDATE/DELETE)

    Args:
        statement: DML 语句
        datasource: 数据源名称（必填，如 "default"、"sales_order" 等）
        confirm_destructive: 确认破坏性操作

    Returns:
        执行结果
    """
    try:
        logger.info("mysql_execute_dml called: statement=%s..., datasource=%s", statement[:100], datasource)
        return _mysql_ops.execute_dml(
            statement=statement,
            datasource=datasource,
            confirm_destructive=confirm_destructive,
        )
    except Exception as e:
        logger.error("mysql_execute_dml error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_execute_ddl(statement: str, datasource: str) -> dict[str, Any]:
    """
    执行 MySQL DDL 语句 (CREATE/ALTER/DROP/TRUNCATE)

    Args:
        statement: DDL 语句
        datasource: 数据源名称（必填，如 "default"、"sales_order" 等）

    Returns:
        执行结果
    """
    try:
        logger.info("mysql_execute_ddl called: statement=%s..., datasource=%s", statement[:100], datasource)
        return _mysql_ops.execute_ddl(statement=statement, datasource=datasource)
    except Exception as e:
        logger.error("mysql_execute_ddl error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}


# =============================================================================
# DataSource 工具（从 datasource_mcp.py 合并）
# =============================================================================


@mcp.tool()
def mysql_datasource_list(
    environment: str | None = "",
) -> dict[str, Any]:
    """
    获取数据源名称列表，支持按环境类型筛选

    Args:
        environment: 环境类型筛选：dev(开发)/test(测试)/prod(现网)，不填返回所有

    Returns:
        包含数据源名称列表的响应
    """
    try:
        logger.info("mysql_datasource_list called: environment=%s", environment)
        datasources = _ds_manager.list_datasources(environment=environment or "")
        return {
            "success": True,
            "data": {
                "datasources": datasources,
                "count": len(datasources),
                "environment": environment if environment else None,
            },
        }
    except Exception as e:
        logger.error("mysql_datasource_list error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_datasource_detail(name: str) -> dict[str, Any]:
    """
    获取指定数据源的详细信息（不含密码）

    Args:
        name: 数据源名称

    Returns:
        包含数据源详细信息的响应（不含密码字段）
    """
    try:
        logger.info("mysql_datasource_detail called: name=%s", name)
        detail = _ds_manager.get_datasource_safe(name)
        if detail is None:
            return {
                "success": False,
                "error": f"Datasource not found: {name}",
                "data": None,
            }
        return {"success": True, "data": detail}
    except Exception as e:
        logger.error("mysql_datasource_detail error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}


@mcp.tool()
def mysql_datasource_add(
    name: str,
    host: str,
    database: str,
    environment: str | None = "dev",
    type: str | None = "mysql",
    port: int | None = 3306,
    user: str | None = "root",
    password: str | None = "",
    description: str | None = "",
) -> dict[str, Any]:
    """
    添加新数据源

    密码如果提供明文，系统会自动加密存储。已存在的数据源名称会返回错误。

    Args:
        name: 数据源名称（唯一标识）
        host: 主机地址
        database: 数据库名
        environment: 环境类型: dev(开发)/test(测试)/prod(现网)，默认 dev
        type: 数据源类型，默认 mysql
        port: 端口号，默认 3306
        user: 用户名，默认 root
        password: 密码（明文，系统自动加密存储）
        description: 数据源描述

    Returns:
        包含添加结果的响应
    """
    try:
        logger.info(
            "mysql_datasource_add called: name=%s, host=%s, database=%s",
            name, host, database,
        )
        result = _ds_manager.add_datasource(
            name=name,
            environment=environment or "dev",
            type=type or "mysql",
            host=host,
            port=port or 3306,
            user=user or "root",
            password=password or "",
            database=database,
            description=description or "",
        )
        return result
    except ValueError as e:
        logger.warning("mysql_datasource_add validation error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}
    except Exception as e:
        logger.error("mysql_datasource_add error: %s", str(e))
        return {"success": False, "error": str(e), "data": None}