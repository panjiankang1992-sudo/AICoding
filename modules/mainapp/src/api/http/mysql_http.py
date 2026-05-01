"""
MySQL HTTP API

提供 MySQL 数据库操作的 HTTP REST 接口
路由使用相对路径，挂载到 /api/mysql 时自动添加前缀
"""
from __future__ import annotations

from typing import Any
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from src.services.mysql.mysql_operations import MySQLOperations
from src.core.logger import logger

# 创建 FastAPI 应用
app = FastAPI(
    title="MySQL API", version="1.0.0", description="MySQL 数据库操作 HTTP 接口"
)

# 创建操作实例
_mysql_ops = MySQLOperations()


# 请求/响应模型
class QueryRequest(BaseModel):
    """查询请求"""

    query: str
    datasource: str = Field(..., description="数据源名称（必填，如 default、sales_order 等）")
    limit: int | None = 5000
    offset: int = 0


class DMLRequest(BaseModel):
    """DML 请求"""

    statement: str
    datasource: str = Field(..., description="数据源名称（必填）")
    confirm_destructive: bool = False


class DDLRequest(BaseModel):
    """DDL 请求"""

    statement: str
    datasource: str = Field(..., description="数据源名称（必填）")


@app.get("/tables")
def list_tables(
    datasource: str = Query(..., description="数据源名称（必填，如 default、sales_order 等）"),
    database: str | None = Query(None, description="数据库名称"),
) -> dict[str, Any]:
    """
    列出数据库中的所有表
    """
    try:
        logger.info("GET /tables: datasource=%s, database=%s", datasource, database)
        return _mysql_ops.list_tables(datasource=datasource, database=database)
    except Exception as e:
        logger.error("list_tables error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tables/{table_name}")
def get_table_details(
    table_name: str,
    datasource: str = Query(..., description="数据源名称（必填）"),
    database: str | None = Query(None, description="数据库名称"),
) -> dict[str, Any]:
    """
    获取表的详细结构信息
    """
    try:
        logger.info("GET /tables/%s: datasource=%s", table_name, datasource)
        return _mysql_ops.get_table_details(
            table_name=table_name, datasource=datasource, database=database
        )
    except Exception as e:
        logger.error("get_table_details error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/query")
def execute_query(request: QueryRequest) -> dict[str, Any]:
    """
    执行 SELECT 查询
    """
    try:
        logger.info("POST /query: %s..., datasource=%s", request.query[:100], request.datasource)
        return _mysql_ops.execute_query(
            query=request.query,
            datasource=request.datasource,
            limit=request.limit,
            offset=request.offset,
        )
    except Exception as e:
        logger.error("execute_query error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/dml")
def execute_dml(request: DMLRequest) -> dict[str, Any]:
    """
    执行 DML 语句 (INSERT/UPDATE/DELETE)
    """
    try:
        logger.info("POST /dml: %s..., datasource=%s", request.statement[:100], request.datasource)
        return _mysql_ops.execute_dml(
            statement=request.statement,
            datasource=request.datasource,
            confirm_destructive=request.confirm_destructive,
        )
    except Exception as e:
        logger.error("execute_dml error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ddl")
def execute_ddl(request: DDLRequest) -> dict[str, Any]:
    """
    执行 DDL 语句 (CREATE/ALTER/DROP/TRUNCATE)
    """
    try:
        logger.info("POST /ddl: %s..., datasource=%s", request.statement[:100], request.datasource)
        return _mysql_ops.execute_ddl(
            statement=request.statement, datasource=request.datasource
        )
    except Exception as e:
        logger.error("execute_ddl error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check() -> dict[str, str]:
    """健康检查"""
    return {"status": "healthy", "service": "mysql-api"}