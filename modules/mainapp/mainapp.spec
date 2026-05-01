# -*- mode: python ; coding: utf-8 -*-
"""
MainApp PyInstaller Spec

打包为单个可执行文件:
    pyinstaller mainapp.spec

产出:
    dist/mainapp          # Linux 可执行文件
    dist/config/         # 默认配置文件

修复说明:
    - 使用 --collect-all importlib_metadata 确保 importlib.metadata 在 frozen binary 中工作
"""
import os
import sys

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(SPEC))

block_cipher = None

a = Analysis(
    ['src/__main__.py'],
    pathex=[PROJECT_ROOT],
    binaries=[],
    datas=[
        # 配置文件（必需）
        ('config/config.yaml', 'config'),
    ],
    # 直接添加 dist-info 作为 data
    # 这些目录在 build 时需要存在，所以用 hiddenimports + collect_all 来触发分析，
    # 然后手动复制 dist-info 到 bundle
    hiddenimports=[
        # importlib.metadata (Python 3.12 stdlib)
        'importlib.metadata',
        'importlib.metadata._adapters',
        'importlib.metadata._collections',
        'importlib.metadata._meta',
        'importlib_metadata',
        # FastMCP + uvicorn
        'fastmcp',
        'fastmcp.server',
        'uvicorn',
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        # FastAPI
        'fastapi',
        'starlette',
        'starlette.routing',
        'starlette.middleware',
        'pydantic',
        # MySQL
        'mysql.connector',
        'mysql.connector.pooling',
        'pymysql',
        # 加密
        'cryptography',
        'cryptography.fernet',
        # 配置 & 日志
        'yaml',
        # 定时任务
        'apscheduler',
        'apscheduler.schedulers',
        'apscheduler.schedulers.background',
        'apscheduler.triggers',
        'apscheduler.triggers.cron',
        # HTTP 客户端
        'httpx',
        'h11',
        'h2',
        # OpenAI (LLM tagger)
        'openai',
        'tenacity',
        # Flask (legacy)
        'flask',
    ],
    hookspath=[],
    hooksconfig={},
    # Collect all data files for packages that use importlib.metadata at runtime
    # Each package's dist-info directory will be copied to _internal
    collect_all=[
        'fastmcp',
        'starlette',
        'uvicorn',
        'fastapi',
        'pydantic',
        'pydantic_settings',
        'mcp',
        'httpx',
        'apscheduler',
    ],
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'PIL',
        'pytest',
        'docker',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='mainapp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=True,  # 去除调试符号，减小体积
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=True,
    upx=True,
    upx_exclude=[],
    name='mainapp',
)