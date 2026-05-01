"""
统一的 REST HTTP API 应用

将 MySQL+数据源、加解密、文件扫描 REST 端点合并到同一个 FastAPI 应用，共用一个端口 (29310)。
路由前缀（通过子应用挂载）：
  - /api/mysql/*        → MySQL 数据库操作
  - /api/datasource/*   → 数据源管理操作
  - /api/encryption/*   → 加解密操作
  - /api/file-scanner/* → 文件扫描记录操作
  - /health             → 健康检查
"""
from __future__ import annotations

from typing import Any
from fastapi import FastAPI

from src.api.http.mysql_http import app as mysql_app
from src.api.http.datasource_http import app as datasource_app
from src.api.http.common_http import encryption_app, file_scanner_app, file_tagger_app

# 创建统一应用
app = FastAPI(
    title="MySQL & Common API",
    version="1.0.0",
    description="MySQL 数据库操作 + 数据源管理 + 加解密 + 文件扫描 REST API",
)

# 挂载子应用（子应用路由使用相对路径，mount 前缀即为 API 路径前缀）
app.mount("/api/mysql", mysql_app)
app.mount("/api/datasource", datasource_app)
app.mount("/api/encryption", encryption_app)
app.mount("/api/file-scanner", file_scanner_app)
app.mount("/api/file-tagger", file_tagger_app)


# 统一健康检查（覆盖子应用各自的 /health）
@app.get("/health")
def health_check() -> dict[str, Any]:
    """统一健康检查"""
    return {
        "status": "healthy",
        "services": ["mysql", "datasource", "encryption", "file-scanner", "file-tagger"],
    }