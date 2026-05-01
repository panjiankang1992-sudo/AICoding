# AGENTS.md

## Quick Start

```bash
# 启动所有服务（MCP + REST HTTP）
python -m src.launcher

# 单独启动 PikPak MCP server
python custom_mcp/pikpak/pikpak_mcp.py

# Run archive bot manually
python skills/archive-bot-downloads/scripts/archive_files.py --source "path" --target "path"

# 生成加密密钥
python -m src.services.datasource.migration --generate-key

# 执行数据源迁移（dry-run 预览）
python -m src.services.datasource.migration --dry-run

# 执行数据源迁移（正式）
python -m src.services.datasource.migration
```

## Key Commands

- **Run tests**: `pytest` (from repo root)
- **Python path**: Scripts must add `sys.path.insert(0, os.getcwd())` to import `custom_mcp`

## Architecture

- **统一启动器**: `src/launcher.py` — 同时启动所有 MCP HTTP 和 REST HTTP 服务
- **MCP Server (MySQL+DataSource)**: `src/api/mcp/mysql_mcp.py` (FastMCP, port 29311, 含数据源管理工具)
- **MCP Server (Common)**: `src/api/mcp/common_mcp.py` (FastMCP, port 29313, 含加解密+文件扫描工具)
- **REST HTTP (统一)**: `src/api/http/app.py` (port 29310, 含 MySQL/DataSource/Encryption/FileScanner/FileTagger)
- **跨平台适配**: `src/core/platform.py` — 平台检测、路径转换、平台感知配置
- **加密服务**: `src/services/encryption/encryption_service.py` (Fernet 对称加密)
- **数据源管理**: `src/services/datasource/datasource_manager.py` (从 datasource_list.json 加载)
- **数据源迁移**: `src/services/datasource/migration.py` (CLI 工具，迁移 config.yaml → datasource_list.json)
- **Core operations**: `custom_mcp/pikpak/func/pikpak_operations.py` (retry logic, rclone backend)
- **Skills**: `skills/{archive-bot-downloads,file_archive,pikpak-sync}/SKILL.md` - each skill is self-contained with scripts and config
- **Specs**: `specs/{number}-{name}/` contains spec.md, plan.md, tasks.md for features

## Port Allocation

| 端口 | 服务 | 协议 |
|------|------|------|
| 29310 | REST HTTP (统一) | HTTP |
| 29311 | MySQL MCP (含数据源管理) | streamable-http |
| 29313 | Common MCP (含加解密+文件扫描) | streamable-http |

## Encryption & DataSource Configuration

### 加密配置 (`config/config.yaml`)

```yaml
encryption:
  salt: "<Fernet key>"  # 44字符 URL-safe base64 编码的 Fernet 密钥
```

- 密钥生成: `python -m src.services.datasource.migration --generate-key`
- 算法: Fernet (AES-128-CBC + HMAC-SHA256)
- 密文识别: 以 `gAAAAAB` 开头的字符串自动识别为 Fernet 密文

### 数据源配置 (`config/datasource_list.json`)

```json
[
  {
    "name": "default",
    "environment": "dev",
    "type": "mysql",
    "host": "192.168.1.8",
    "port": 3306,
    "user": "root",
    "password": "gAAAAAB...",
    "database": "aicoding",
    "description": "开发环境-默认数据库"
  }
]
```

- `environment`: 支持 `dev`/`开发`、`test`/`测试`、`prod`/`现网` 自动映射
- `password`: 加密后的 Fernet 密文，系统启动时自动解密
- 向后兼容: 若 datasource_list.json 不存在，回退到 config.yaml 读取

### MCP Tools

| MCP 工具名 | 说明 | 服务 |
|-------------|------|------|
| `mysql_list_tables` | 列出数据库表 | MySQL MCP (29311) |
| `mysql_get_table_details` | 获取表结构 | MySQL MCP (29311) |
| `mysql_execute_query` | 执行 SELECT 查询 | MySQL MCP (29311) |
| `mysql_execute_dml` | 执行 DML 语句 | MySQL MCP (29311) |
| `mysql_execute_ddl` | 执行 DDL 语句 | MySQL MCP (29311) |
| `mysql_datasource_list` | 查询数据源列表 | MySQL MCP (29311) |
| `mysql_datasource_detail` | 查询数据源详情 | MySQL MCP (29311) |
| `encrypt_text` | 加密明文 | Common MCP (29313) |
| `decrypt_text` | 解密密文 | Common MCP (29313) |
| `file_scan_trigger` | 触发文件扫描 | Common MCP (29313) |
| `file_scan_list` | 查询文件记录列表 | Common MCP (29313) |
| `file_scan_detail` | 查询文件记录详情 | Common MCP (29313) |

### HTTP API

| 路径 | 方法 | 说明 |
|------|------|------|
| `/api/encryption/encrypt` | POST | 加密明文 |
| `/api/encryption/decrypt` | POST | 解密密文 |
| `/api/encryption/health` | GET | 加密服务健康检查 |
| `/api/datasource/list` | GET | 数据源列表（支持 `?environment=dev` 筛选） |
| `/api/datasource/detail/{name}` | GET | 数据源详情（不含密码） |
| `/api/datasource/health` | GET | 数据源服务健康检查 |

## Critical Config

### config/config.yaml

- `encryption.salt`: Fernet 加密密钥 (44字符 base64)
- `mysql.default.*`: MySQL 连接配置（密码已加密为 Fernet 密文）
- `rclone.http_url`: rclone-module 服务地址 (`http://127.0.0.1:29314`)
- `file_scanner.scan_dirs`: Windows 扫描目录 (`X:/私人硬盘/OpenClaw`)
- `file_scanner.scan_dirs_wsl`: WSL 扫描目录 (`/mnt/x/私人硬盘/OpenClaw`)
- `file_scanner.*`: 文件扫描定时任务配置

### config/datasource_list.json

- 独立数据源配置文件，包含所有 MySQL 连接信息
- 每个数据源含 `name`, `environment`, `type`, `host`, `port`, `user`, `password`(加密), `database`, `description`
- 默认包含 `default` (aicoding) 和 `sales_order` 两个数据源

## Skills Execution Pattern

Skills that run Python scripts follow this pattern:
1. `where python` to find interpreter
2. `cd` to skill's `scripts/` directory
3. Execute `archive_files.py` with `--source`, `--target`, `--dry-run`

## Spec Workflow (speckit)

If using speckit-* skills:
1. `speckit-specify` - create spec.md from description
2. `speckit-plan` - generate plan.md
3. `speckit-tasks` - generate tasks.md
4. `speckit-implement` - execute tasks

## Important Conventions

- **跨平台路径**: 项目支持 Windows 和 WSL 双平台运行，详见 `src/core/platform.py`
  - `Config.get("key")` 自动选择 `{key}_win` 或 `{key}_wsl` 后缀配置项
  - `to_platform_path()` 自动将 Windows 路径转换为当前平台格式
  - `resolve_executable_path()` 自动适配可执行文件路径 + PATH 查找
  - `get_scan_dirs_for_platform()` 自动转换扫描目录列表
  - WSL 检测: 读取 `/proc/version` 中是否包含 "Microsoft" 或 "WSL"
- **File organization**: media→`media/yyyyMM/yyyyMMdd/`, ebooks→`ebook/` (UUID cleaned), other→`other/`
- **Ebook cleanup**: Removes UUIDs, timestamps, consecutive separators (e.g., `满唐华彩---8ce47b46...txt` → `满唐华彩.txt`)
- **Retry**: Default 10 retries with exponential backoff
- **Concurrency**: ThreadPoolExecutor with 5 max transfers
- **Encryption**: Fernet 对称加密，密钥在 config.yaml 的 `encryption.salt`，密文以 `gAAAAAB` 开头自动识别
- **DataSource**: 配置独立于 config.yaml，存储在 `config/datasource_list.json`，支持中英文环境映射
- **Backward compat**: ConnectionManager 优先读 datasource_list.json，回退到 config.yaml；密码自动解密

## Platform Notes

- 项目支持 Windows 和 WSL 双平台运行
- 跨平台适配核心模块: `src/core/platform.py`
- 配置约定: 在 `config.yaml` 中使用 `{key}_win` / `{key}_wsl` 后缀指定平台特定值
  - `Config.get("rclone.http_url")` 在 Windows 自动读 `rclone.http_url_win`，在 WSL 自动读 `rclone.http_url_wsl`
  - 列表类型的配置项（如 `scan_dirs_wsl`）会完全替换基础键的值
- 可执行文件查找: `resolve_executable_path()` 先检查配置路径是否存在并可执行，再在 PATH 中查找
- Windows 环境下 `rclone.exe` 路径需正确配置；WSL 环境下默认查找 `/usr/bin/rclone`
- WSL 检测: 读取 `/proc/version` 文件中是否包含 "Microsoft" 或 "WSL"

## User Preferences

- **Language**: Chinese (use Chinese for all responses)

使用 oh-my-opencode 的多代理模式，所有子代理回复和规划必须使用简体中文。
优先使用异步 sub-agents 处理并行任务。