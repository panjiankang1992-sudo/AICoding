"""
MainApp 统一可执行入口

打包后的单文件入口，支持子命令启动各服务。

使用示例:
    mainapp http                      # 启动 REST HTTP 服务
    mainapp mysql-mcp                 # 启动 MySQL MCP
    mainapp common-mcp                # 启动 Common MCP
    mainapp all                       # 启动所有服务
    mainapp mysql-mcp --transport stdio  # stdio 模式
    mainapp http --port 8080          # 自定义端口
"""
from __future__ import annotations

import os
import sys

# PyInstaller 打包后需要从项目根目录读取 config/
# _MEIPASS 是 PyInstaller 的临时解压目录，开发模式走项目根目录
if getattr(sys, "frozen", False):
    # 打包模式：可执行文件所在目录
    _app_root = os.path.dirname(sys.executable)
else:
    # 开发模式：项目根目录
    _app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if _app_root not in sys.path:
    sys.path.insert(0, _app_root)

# 设置 PROJECT_ROOT 环境变量，让 DataSourceManager 等模块找到 config/
os.environ.setdefault("PROJECT_ROOT", _app_root)

import argparse
import threading
import time

import uvicorn

from src.api.mcp.mysql_mcp import get_mcp_app as get_mysql_mcp_app, mcp as mysql_mcp
from src.api.mcp.common_mcp import get_mcp_app as get_common_mcp_app, mcp as common_mcp
from src.api.http.app import app as rest_app
from src.services.datasource.datasource_manager import DataSourceManager


# =============================================================================
# Service Runners
# =============================================================================


def run_mysql_mcp_http(host: str = "0.0.0.0", port: int = 29311) -> None:
    """启动 MySQL MCP 服务 (streamable-http)"""
    try:
        ds_manager = DataSourceManager()
        print(f"[DataSource] 已加载 {len(ds_manager.list_datasources())} 个数据源")
    except Exception as e:
        print(f"[DataSource] 数据源管理器初始化失败: {e}")

    app = get_mysql_mcp_app()
    print(f"[MySQL MCP] 启动服务 on {host}:{port} (streamable-http)")
    uvicorn.run(app, host=host, port=port, log_level="info")


def run_common_mcp_http(host: str = "0.0.0.0", port: int = 29313) -> None:
    """启动 Common MCP 服务 (streamable-http)"""
    app = get_common_mcp_app()
    print(f"[Common MCP] 启动服务 on {host}:{port} (streamable-http)")
    uvicorn.run(app, host=host, port=port, log_level="info")


def run_rest_http(host: str = "0.0.0.0", port: int = 29310) -> None:
    """启动统一 REST HTTP API 服务"""
    try:
        ds_manager = DataSourceManager()
        print(f"[DataSource] 已加载 {len(ds_manager.list_datasources())} 个数据源")
    except Exception as e:
        print(f"[DataSource] 数据源管理器初始化失败: {e}")

    print(f"[REST HTTP] 启动统一服务 on {host}:{port}")
    uvicorn.run(rest_app, host=host, port=port, log_level="info")


def run_mysql_mcp_stdio() -> None:
    """启动 MySQL MCP 服务 (stdio)"""
    print("[MySQL MCP] 启动服务 (stdio)")
    mysql_mcp.run(transport="stdio")


def run_common_mcp_stdio() -> None:
    """启动 Common MCP 服务 (stdio)"""
    print("[Common MCP] 启动服务 (stdio)")
    common_mcp.run(transport="stdio")


def run_all() -> None:
    """启动所有服务"""
    print("=" * 70)
    print("MainApp 服务启动器")
    print("=" * 70)

    try:
        ds_manager = DataSourceManager()
        print(f"[DataSource] 已加载 {len(ds_manager.list_datasources())} 个数据源")
    except Exception as e:
        print(f"[DataSource] 数据源管理器初始化失败: {e}")

    threads = []

    for target, name, port in [
        (run_mysql_mcp_http, "MySQL-MCP-HTTP", 29311),
        (run_common_mcp_http, "Common-MCP-HTTP", 29313),
        (run_rest_http, "REST-HTTP", 29310),
    ]:
        t = threading.Thread(target=target, daemon=True, name=name)
        t.start()
        threads.append(t)

    # 文件扫描定时任务
    try:
        from src.services.file_scanner.scheduler import FileScanScheduler
        scheduler = FileScanScheduler()
        scheduler.start()
    except Exception as e:
        print(f"[FileScanner] 定时任务启动失败: {e}")

    host = "0.0.0.0"
    print("\n" + "=" * 70)
    print("所有服务已启动!")
    print("=" * 70)
    print(f"\n端口分配:")
    print(f"  REST HTTP:   http://{host}:29310")
    print(f"  MySQL MCP:  http://{host}:29311/mcp")
    print(f"  Common MCP:  http://{host}:29313/mcp")
    print("\n按 Ctrl+C 停止服务...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[Shutdown] 正在停止服务...")


# =============================================================================
# CLI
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
        prog="mainapp",
        description="MainApp 统一服务启动器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
可用服务:
  all           启动所有服务
  http          REST HTTP API (端口 29310)
  mysql-mcp     MySQL MCP streamable-http (端口 29311)
  common-mcp    Common MCP streamable-http (端口 29313)
  mysql-stdio   MySQL MCP stdio (用于 AI Agent)
  common-stdio  Common MCP stdio (用于 AI Agent)

示例:
  mainapp http              # 启动 REST HTTP
  mainapp mysql-mcp         # 启动 MySQL MCP
  mainapp all               # 全部启动
  mainapp http --port 8080  # 自定义端口
""",
    )
    parser.add_argument(
        "service",
        choices=list(SERVICE_MAP.keys()) + ["all"],
        help="要启动的服务",
    )
    parser.add_argument("--host", default="0.0.0.0", help="监听地址 (默认: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=None, help="监听端口")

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
            runner()


if __name__ == "__main__":
    main()
