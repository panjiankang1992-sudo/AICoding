"""
MySQL & PikPak API 统一启动器

同时启动 MCP (streamable-http) 和 HTTP 服务，端口分配：
- MySQL MCP HTTP: 28310
- PikPak MCP HTTP: 28311
- MySQL REST HTTP: 28312
- PikPak REST HTTP: 28313

使用示例:
    # 启动所有服务
    from src.launcher import run_all
    run_all()

    # 或单独启动
    python -m src.launcher
"""

import asyncio
import threading
import uvicorn

# MCP HTTP API 应用
from src.api.mcp.mysql_mcp import get_mcp_app as get_mysql_mcp_app
from src.api.mcp.pikpak_mcp import get_mcp_app as get_pikpak_mcp_app

# REST API 应用
from src.api.http.mysql_http import app as mysql_http_app
from src.api.http.pikpak_http import app as pikpak_http_app


# =============================================================================
# MCP Services (streamable-http)
# =============================================================================


def run_mysql_mcp_http(host: str = "127.0.0.1", port: int = 28310):
    """
    启动 MySQL MCP 服务 (streamable-http)

    Args:
        host: 服务地址
        port: 服务端口
    """
    app = get_mysql_mcp_app()
    print(f"[MySQL MCP] 启动服务 on {host}:{port} (streamable-http)")
    uvicorn.run(app, host=host, port=port, log_level="info")


def run_pikpak_mcp_http(host: str = "127.0.0.1", port: int = 28311):
    """
    启动 PikPak MCP 服务 (streamable-http)

    Args:
        host: 服务地址
        port: 服务端口
    """
    app = get_pikpak_mcp_app()
    print(f"[PikPak MCP] 启动服务 on {host}:{port} (streamable-http)")
    uvicorn.run(app, host=host, port=port, log_level="info")


# =============================================================================
# REST HTTP Services
# =============================================================================


def run_mysql_http(host: str = "127.0.0.1", port: int = 28312):
    """
    启动 MySQL REST HTTP API 服务

    Args:
        host: 服务地址
        port: 服务端口
    """
    print(f"[MySQL HTTP] 启动服务 on {host}:{port}")
    uvicorn.run(mysql_http_app, host=host, port=port, log_level="info")


def run_pikpak_http(host: str = "127.0.0.1", port: int = 28313):
    """
    启动 PikPak REST HTTP API 服务

    Args:
        host: 服务地址
        port: 服务端口
    """
    print(f"[PikPak HTTP] 启动服务 on {host}:{port}")
    uvicorn.run(pikpak_http_app, host=host, port=port, log_level="info")


# =============================================================================
# MCP Stdio (for AI Agent)
# =============================================================================


def run_mysql_mcp_stdio():
    """启动 MySQL MCP 服务 (stdio - 用于 AI Agent)"""
    from src.api.mcp.mysql_mcp import mcp as mysql_mcp

    print(f"[MySQL MCP] 启动服务 (stdio)")
    mysql_mcp.run(transport="stdio")


def run_pikpak_mcp_stdio():
    """启动 PikPak MCP 服务 (stdio - 用于 AI Agent)"""
    from src.api.mcp.pikpak_mcp import mcp as pikpak_mcp

    print(f"[PikPak MCP] 启动服务 (stdio)")
    pikpak_mcp.run(transport="stdio")


# =============================================================================
# Convenience Functions
# =============================================================================


def run_mcp_services(
    host: str = "127.0.0.1", mysql_port: int = 28310, pikpak_port: int = 28311
):
    """
    启动所有 MCP HTTP 服务 (在独立线程中)
    """
    mysql_thread = threading.Thread(
        target=run_mysql_mcp_http,
        args=(host, mysql_port),
        daemon=True,
        name="MySQL-MCP-HTTP",
    )
    mysql_thread.start()

    pikpak_thread = threading.Thread(
        target=run_pikpak_mcp_http,
        args=(host, pikpak_port),
        daemon=True,
        name="PikPak-MCP-HTTP",
    )
    pikpak_thread.start()

    print(f"[MCP HTTP] MySQL MCP: http://{host}:{mysql_port}/mcp")
    print(f"[MCP HTTP] PikPak MCP: http://{host}:{pikpak_port}/mcp")

    return mysql_thread, pikpak_thread


def run_http_services(
    host: str = "127.0.0.1", mysql_port: int = 28312, pikpak_port: int = 28313
):
    """
    启动所有 REST HTTP 服务 (在独立线程中)
    """
    mysql_thread = threading.Thread(
        target=run_mysql_http,
        args=(host, mysql_port),
        daemon=True,
        name="MySQL-REST-HTTP",
    )
    mysql_thread.start()

    pikpak_thread = threading.Thread(
        target=run_pikpak_http,
        args=(host, pikpak_port),
        daemon=True,
        name="PikPak-REST-HTTP",
    )
    pikpak_thread.start()

    print(f"[REST HTTP] MySQL: http://{host}:{mysql_port}")
    print(f"[REST HTTP] PikPak: http://{host}:{pikpak_port}")

    return mysql_thread, pikpak_thread


def run_all():
    """
    启动所有服务 (MCP HTTP + REST HTTP)

    注意:
    - MCP HTTP 服务用于程序调用 MCP 协议
    - REST HTTP 服务用于普通 REST API 调用
    - MCP stdio 用于 AI Agent 直接调用
    """
    print("=" * 70)
    print("MySQL & PikPak API 服务启动器")
    print("=" * 70)

    # 启动 MCP HTTP 服务
    print("\n[MCP Services (streamable-http)]")
    run_mcp_services()

    # 启动 REST HTTP 服务
    print("\n[REST HTTP Services]")
    run_http_services()

    print("\n" + "=" * 70)
    print("所有服务已启动!")
    print("=" * 70)
    print("\n端口分配:")
    print("  - MySQL MCP (streamable-http):  http://127.0.0.1:28310/mcp")
    print("  - PikPak MCP (streamable-http): http://127.0.0.1:28311/mcp")
    print("  - MySQL REST HTTP:              http://127.0.0.1:28312")
    print("  - PikPak REST HTTP:             http://127.0.0.1:28313")
    print("\n按 Ctrl+C 停止服务...")

    try:
        while True:
            asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n[Shutdown] 正在停止服务...")


if __name__ == "__main__":
    run_all()
