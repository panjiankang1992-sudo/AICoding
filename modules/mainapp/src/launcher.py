"""
MainApp 统一启动器

支持全量启动和单独启动各个服务，端口分配：
- REST HTTP (统一): 29310  (MySQL + 加解密 + 文件扫描 + 数据源 REST API)
- MySQL MCP HTTP:   29311  (含数据源管理工具)
- Common MCP HTTP:   29313  (含加解密 + 文件扫描 + 文件标签工具)

使用示例:
    # 启动所有服务
    python -m src.launcher
    python -m src.launcher --service all

    # 单独启动某个服务
    python -m src.launcher --service http
    python -m src.launcher --service mysql-mcp
    python -m src.launcher --service common-mcp

    # 自定义端口
    python -m src.launcher --service http --port 8080
"""
from __future__ import annotations

import argparse
import os
import sys

# 确保项目根目录在 sys.path 中，支持直接运行 python src/launcher.py
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import threading
import time

import uvicorn

# MCP HTTP API 应用
from src.api.mcp.mysql_mcp import get_mcp_app as get_mysql_mcp_app
from src.api.mcp.common_mcp import get_mcp_app as get_common_mcp_app

# REST API 应用 (统一)
from src.api.http.app import app as rest_app

# 数据源管理服务初始化
from src.services.datasource.datasource_manager import DataSourceManager


# =============================================================================
# Service Runners
# =============================================================================


def run_mysql_mcp_http(host: str = "127.0.0.1", port: int = 29311) -> None:
    """启动 MySQL MCP 服务 (streamable-http) — 含数据源管理工具"""
    # 初始化数据源管理器
    try:
        ds_manager = DataSourceManager()
        print(f"[DataSource] 数据源管理器初始化完成，加载了 {len(ds_manager.list_datasources())} 个数据源")
    except Exception as e:
        print(f"[DataSource] 数据源管理器初始化失败: {e}（将使用 config.yaml 回退模式）")

    app = get_mysql_mcp_app()
    print(f"[MySQL MCP] 启动服务 on {host}:{port} (streamable-http)")
    uvicorn.run(app, host=host, port=port, log_level="info")


def run_common_mcp_http(host: str = "127.0.0.1", port: int = 29313) -> None:
    """启动通用 MCP 服务 (streamable-http) — 含加解密 + 文件扫描 + 文件标签工具"""
    app = get_common_mcp_app()
    print(f"[Common MCP] 启动服务 on {host}:{port} (streamable-http)")
    uvicorn.run(app, host=host, port=port, log_level="info")


def run_rest_http(host: str = "127.0.0.1", port: int = 29310) -> None:
    """启动统一 REST HTTP API 服务"""
    # 初始化数据源管理器
    try:
        ds_manager = DataSourceManager()
        print(f"[DataSource] 数据源管理器初始化完成，加载了 {len(ds_manager.list_datasources())} 个数据源")
    except Exception as e:
        print(f"[DataSource] 数据源管理器初始化失败: {e}（将使用 config.yaml 回退模式）")

    print(f"[REST HTTP] 启动统一服务 on {host}:{port}")
    uvicorn.run(rest_app, host=host, port=port, log_level="info")


# =============================================================================
# MCP Stdio (for AI Agent)
# =============================================================================


def run_mysql_mcp_stdio() -> None:
    """启动 MySQL MCP 服务 (stdio - 用于 AI Agent)"""
    from src.api.mcp.mysql_mcp import mcp as mysql_mcp

    print("[MySQL MCP] 启动服务 (stdio)")
    mysql_mcp.run(transport="stdio")


def run_common_mcp_stdio() -> None:
    """启动通用 MCP 服务 (stdio - 用于 AI Agent)"""
    from src.api.mcp.common_mcp import mcp as common_mcp

    print("[Common MCP] 启动服务 (stdio)")
    common_mcp.run(transport="stdio")


# =============================================================================
# All-in-One Launcher
# =============================================================================


def run_all() -> None:
    """
    启动所有服务 (MCP HTTP + REST HTTP + 定时任务)

    端口分配:
      - 29310: REST HTTP (MySQL + DataSource + Encryption + FileScanner 统一)
      - 29311: MySQL MCP (streamable-http, 含数据源管理工具)
      - 29313: Common MCP (streamable-http, 含加解密 + 文件扫描 + 文件标签工具)

    注意:
    - REST HTTP 服务统一在 29310 端口
    - MCP HTTP 服务用于程序调用 MCP 协议
    - MCP stdio 用于 AI Agent 直接调用
    - 定时扫描任务随服务自动启动（如已配置）
    """
    print("=" * 70)
    print("MySQL & Common API 服务启动器")
    print("=" * 70)

    # 初始化数据源管理器（加载数据源配置）
    try:
        ds_manager = DataSourceManager()
        print(
            f"[DataSource] 数据源管理器初始化完成，加载了 {len(ds_manager.list_datasources())} 个数据源"
        )
    except Exception as e:
        print(
            f"[DataSource] 数据源管理器初始化失败: {str(e)}（将使用 config.yaml 回退模式）"
        )

    # 启动 MCP HTTP 服务
    mysql_thread = threading.Thread(
        target=run_mysql_mcp_http, daemon=True, name="MySQL-MCP-HTTP"
    )
    mysql_thread.start()

    common_thread = threading.Thread(
        target=run_common_mcp_http, daemon=True, name="Common-MCP-HTTP"
    )
    common_thread.start()

    # 启动统一 REST HTTP 服务
    http_thread = threading.Thread(
        target=run_rest_http, daemon=True, name="REST-HTTP"
    )
    http_thread.start()

    # 启动文件扫描定时任务
    print("\n[File Scanner Scheduler]")
    from src.services.file_scanner.scheduler import FileScanScheduler

    scheduler = FileScanScheduler()
    scheduler.start()

    print("\n" + "=" * 70)
    print("所有服务已启动!")
    print("=" * 70)
    print("\n端口分配:")
    print("  - REST HTTP (统一):                          http://127.0.0.1:29310")
    print("    - MySQL API:                               http://127.0.0.1:29310/api/mysql/")
    print("    - DataSource API:                          http://127.0.0.1:29310/api/datasource/")
    print("    - Encryption API:                          http://127.0.0.1:29310/api/encryption/")
    print("    - File Scanner API:                       http://127.0.0.1:29310/api/file-scanner/")
    print("    - File Tagger API:                         http://127.0.0.1:29310/api/file-tagger/")
    print("  - MySQL MCP (streamable-http):              http://127.0.0.1:29311/mcp")
    print("  - Common MCP (streamable-http):             http://127.0.0.1:29313/mcp")
    print("\n按 Ctrl+C 停止服务...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[Shutdown] 正在停止服务...")
        scheduler.stop()


# =============================================================================
# CLI Entry Point
# =============================================================================

SERVICE_MAP = {
    "http": ("REST HTTP API", run_rest_http, 29310),
    "mysql-mcp": ("MySQL MCP", run_mysql_mcp_http, 29311),
    "common-mcp": ("Common MCP", run_common_mcp_http, 29313),
    "mysql-stdio": ("MySQL MCP (stdio)", run_mysql_mcp_stdio, None),
    "common-stdio": ("Common MCP (stdio)", run_common_mcp_stdio, None),
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="MainApp 服务启动器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
可用服务:
  all           启动所有服务 (默认)
  http          REST HTTP API (端口 29310)
  mysql-mcp     MySQL MCP streamable-http (端口 29311)
  common-mcp    Common MCP streamable-http (端口 29313)
  mysql-stdio   MySQL MCP stdio (用于 AI Agent)
  common-stdio  Common MCP stdio (用于 AI Agent)

示例:
  python -m src.launcher                          # 启动所有服务
  python -m src.launcher --service http           # 单独启动 REST HTTP
  python -m src.launcher --service mysql-mcp       # 单独启动 MySQL MCP
  python -m src.launcher --service mysql-stdio     # MySQL MCP stdio 模式
  python -m src.launcher --service http --port 8080  # 自定义端口
""",
    )
    parser.add_argument(
        "--service",
        default="all",
        choices=list(SERVICE_MAP.keys()) + ["all"],
        help="要启动的服务 (默认: all)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="监听地址 (默认: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=None, help="监听端口 (默认: 服务专用端口)")

    args = parser.parse_args()

    if args.service == "all":
        run_all()
    else:
        name, runner, default_port = SERVICE_MAP[args.service]
        port = args.port or default_port

        if port:
            print(f"[{name}] 启动服务 on {args.host}:{port}")
            runner(host=args.host, port=port)
        else:
            # stdio 模式不需要 host/port
            runner()


if __name__ == "__main__":
    main()
