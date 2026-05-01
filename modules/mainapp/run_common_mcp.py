"""
Common MCP 服务独立启动入口 (streamable-http + stdio)

提供加解密、文件扫描、文件标签工具。

启动方式:
    # HTTP 模式 (默认)
    python run_common_mcp.py [--host HOST] [--port PORT]

    # stdio 模式 (用于 AI Agent 直接调用)
    python run_common_mcp.py --transport stdio

默认端口: 29313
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
from src.api.mcp.common_mcp import get_mcp_app, mcp as common_mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Common MCP 服务 (加解密 + 文件扫描 + 文件标签)")
    parser.add_argument(
        "--transport",
        choices=["http", "stdio"],
        default="http",
        help="传输模式: http (streamable-http) 或 stdio (默认: http)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="监听地址 (默认: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=29313, help="监听端口 (默认: 29313)")
    args = parser.parse_args()

    if args.transport == "stdio":
        print("[Common MCP] 启动服务 (stdio)")
        common_mcp.run(transport="stdio")
    else:
        app = get_mcp_app()
        print(f"[Common MCP] 启动服务 on {args.host}:{args.port} (streamable-http)")
        print(f"  - MCP 端点: http://{args.host}:{args.port}/mcp")
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()