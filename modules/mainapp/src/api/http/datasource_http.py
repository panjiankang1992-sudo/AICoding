"""
数据源管理 HTTP API

提供数据源的增删查改 HTTP REST 接口
"""
from __future__ import annotations

from typing import Any
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from src.services.datasource.datasource_manager import DataSourceManager
from src.core.logger import logger

# 创建 FastAPI 应用
app = FastAPI(
    title="DataSource API", version="1.0.0", description="数据源管理 HTTP 接口"
)

# 创建数据源管理器实例
_ds_manager = DataSourceManager()


# ---------------------------------------------------------------------------
# 请求模型
# ---------------------------------------------------------------------------


class AddDatasourceRequest(BaseModel):
    """添加数据源请求"""

    name: str = Field(..., description="数据源名称（唯一标识）")
    environment: str = Field("dev", description="环境类型: dev/test/prod 或 开发/测试/现网")
    type: str = Field("mysql", description="数据源类型，默认 mysql")
    host: str = Field(..., description="主机地址")
    port: int = Field(3306, description="端口号，默认 3306")
    user: str = Field("root", description="用户名，默认 root")
    password: str = Field("", description="密码（明文，系统自动加密存储）")
    database: str = Field(..., description="数据库名")
    description: str = Field("", description="数据源描述")


# ---------------------------------------------------------------------------
# API 端点
# ---------------------------------------------------------------------------


@app.get("/list")
def list_datasources(
    environment: str = Query(
        "", description="环境类型筛选：dev(开发)/test(测试)/prod(现网)，不填返回所有"
    ),
) -> dict[str, Any]:
    """
    获取数据源名称列表，支持按环境类型筛选
    """
    try:
        logger.info("GET /api/datasource/list: environment=%s", environment)
        datasources = _ds_manager.list_datasources(environment=environment)
        return {
            "success": True,
            "data": {
                "datasources": datasources,
                "count": len(datasources),
                "environment": environment if environment else None,
            },
        }
    except Exception as e:
        logger.error("list_datasources error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/add")
def add_datasource(request: AddDatasourceRequest) -> dict[str, Any]:
    """
    添加新数据源

    密码如果提供明文，系统会自动加密存储。
    已存在的数据源名称会返回错误。
    """
    try:
        logger.info("POST /api/datasource/add: name=%s, host=%s", request.name, request.host)
        result = _ds_manager.add_datasource(
            name=request.name,
            environment=request.environment,
            type=request.type,
            host=request.host,
            port=request.port,
            user=request.user,
            password=request.password,
            database=request.database,
            description=request.description,
        )
        return result
    except ValueError as e:
        logger.warning("add_datasource validation error: %s", str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("add_datasource error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/detail/{name}")
def get_datasource_detail(name: str) -> dict[str, Any]:
    """
    获取指定数据源的详细信息（不含密码）
    """
    try:
        logger.info("GET /api/datasource/detail/%s", name)
        detail = _ds_manager.get_datasource_safe(name)
        if detail is None:
            raise HTTPException(status_code=404, detail=f"Datasource not found: {name}")
        return {"success": True, "data": detail}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("get_datasource_detail error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health_check() -> dict[str, str]:
    """数据源服务健康检查"""
    return {"status": "healthy", "service": "datasource-api"}
