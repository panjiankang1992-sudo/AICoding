"""
MySQL MCP 服务独立启动入口 (streamable-http + stdio)

启动方式:
    # HTTP 模式 (默认)
    python run_mysql_mcp.py [--host HOST] [--port PORT]

    # stdio 模式 (用于 AI Agent 直接调用)
    python run_mysql_mcp.py --transport stdio

默认端口: 29311
"""
from __future__ import annotations

import argparse
import os
import sys

# 确保项目根目录在 sys.path 中
_project_root = os.path.dirname(os.path.abspath(__file__))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import uvicorn
from src.api.mcp.mysql_mcp import get_mcp_app, mcp as mysql_mcp
from src.services.datasource.datasource_manager import DataSourceManager


def main() -> None:
    parser = argparse.ArgumentParser(description="MySQL MCP 服务")
    parser.add_argument(
        "--transport",
        choices=["http", "stdio"],
        default="http",
        help="传输模式: http (streamable-http) 或 stdio (默认: http)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="监听地址 (默认: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=29311, help="监听端口 (默认: 29311)")
    args = parser.parse_args()

    # 初始化数据源管理器
    try:
        ds_manager = DataSourceManager()
        print(f"[DataSource] 数据源管理器初始化完成，加载了 {len(ds_manager.list_datasources())} 个数据源")
    except Exception as e:
        print(f"[DataSource] 数据源管理器初始化失败: {e}（将使用 config.yaml 回退模式）")

    if args.transport == "stdio":
        print("[MySQL MCP] 启动服务 (stdio)")
        mysql_mcp.run(transport="stdio")
    else:
        app = get_mcp_app()
        print(f"[MySQL MCP] 启动服务 on {args.host}:{args.port} (streamable-http)")
        print(f"  - MCP 端点: http://{args.host}:{args.port}/mcp")
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()