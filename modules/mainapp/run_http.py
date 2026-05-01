"""
统一 REST HTTP API 独立启动入口

启动方式:
    python run_http.py [--host HOST] [--port PORT]

默认端口: 29310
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
from src.api.http.app import app
from src.services.datasource.datasource_manager import DataSourceManager


def main() -> None:
    parser = argparse.ArgumentParser(description="MainApp REST HTTP API 服务")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址 (默认: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=29310, help="监听端口 (默认: 29310)")
    args = parser.parse_args()

    # 初始化数据源管理器
    try:
        ds_manager = DataSourceManager()
        print(f"[DataSource] 数据源管理器初始化完成，加载了 {len(ds_manager.list_datasources())} 个数据源")
    except Exception as e:
        print(f"[DataSource] 数据源管理器初始化失败: {e}（将使用 config.yaml 回退模式）")

    print(f"[REST HTTP] 启动统一服务 on {args.host}:{args.port}")
    print(f"  - MySQL API:         http://{args.host}:{args.port}/api/mysql/")
    print(f"  - DataSource API:    http://{args.host}:{args.port}/api/datasource/")
    print(f"  - Encryption API:    http://{args.host}:{args.port}/api/encryption/")
    print(f"  - File Scanner API:  http://{args.host}:{args.port}/api/file-scanner/")
    print(f"  - File Tagger API:   http://{args.host}:{args.port}/api/file-tagger/")
    print(f"  - Health Check:      http://{args.host}:{args.port}/health")

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()