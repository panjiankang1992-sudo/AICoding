"""
MySQL HTTP API

提供 MySQL 数据库操作的 HTTP REST 接口
"""

from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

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
    datasource: Optional[str] = "default"
    limit: Optional[int] = 5000
    offset: int = 0


class DMLRequest(BaseModel):
    """DML 请求"""

    statement: str
    datasource: Optional[str] = "default"
    confirm_destructive: bool = False


class DDLRequest(BaseModel):
    """DDL 请求"""

    statement: str
    datasource: Optional[str] = "default"


@app.get("/api/mysql/tables")
def list_tables(
    datasource: str = Query("default", description="数据源名称"),
    database: Optional[str] = Query(None, description="数据库名称"),
) -> Dict[str, Any]:
    """
    列出数据库中的所有表
    """
    try:
        logger.info(
            f"GET /api/mysql/tables: datasource={datasource}, database={database}"
        )
        return _mysql_ops.list_tables(datasource=datasource, database=database)
    except Exception as e:
        logger.error(f"list_tables error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/mysql/tables/{table_name}")
def get_table_details(
    table_name: str,
    datasource: str = Query("default", description="数据源名称"),
    database: Optional[str] = Query(None, description="数据库名称"),
) -> Dict[str, Any]:
    """
    获取表的详细结构信息
    """
    try:
        logger.info(f"GET /api/mysql/tables/{table_name}")
        return _mysql_ops.get_table_details(
            table_name=table_name, datasource=datasource, database=database
        )
    except Exception as e:
        logger.error(f"get_table_details error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/mysql/query")
def execute_query(request: QueryRequest) -> Dict[str, Any]:
    """
    执行 SELECT 查询
    """
    try:
        logger.info(f"POST /api/mysql/query: {request.query[:100]}...")
        return _mysql_ops.execute_query(
            query=request.query,
            datasource=request.datasource,
            limit=request.limit,
            offset=request.offset,
        )
    except Exception as e:
        logger.error(f"execute_query error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/mysql/dml")
def execute_dml(request: DMLRequest) -> Dict[str, Any]:
    """
    执行 DML 语句 (INSERT/UPDATE/DELETE)
    """
    try:
        logger.info(f"POST /api/mysql/dml: {request.statement[:100]}...")
        return _mysql_ops.execute_dml(
            statement=request.statement,
            datasource=request.datasource,
            confirm_destructive=request.confirm_destructive,
        )
    except Exception as e:
        logger.error(f"execute_dml error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/mysql/ddl")
def execute_ddl(request: DDLRequest) -> Dict[str, Any]:
    """
    执行 DDL 语句 (CREATE/ALTER/DROP/TRUNCATE)
    """
    try:
        logger.info(f"POST /api/mysql/ddl: {request.statement[:100]}...")
        return _mysql_ops.execute_ddl(
            statement=request.statement, datasource=request.datasource
        )
    except Exception as e:
        logger.error(f"execute_ddl error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check() -> Dict[str, str]:
    """健康检查"""
    return {"status": "healthy", "service": "mysql-api"}
