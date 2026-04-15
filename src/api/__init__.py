"""
API 模块

包含 API 路由和依赖注入
"""

from src.api.v1.user import user_bp
from src.api.v1.order import order_bp

# MySQL & PikPak MCP & HTTP APIs
from src.api.mcp import mysql_mcp, pikpak_mcp

__all__ = ["user_bp", "order_bp", "mysql_mcp", "pikpak_mcp"]
