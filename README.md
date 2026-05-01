# Python 工程公共组件库

一个提供日志、配置、线程池等基础设施组件的 Python 库。

## 功能特性

### 1. 全局日志组件 (`src/core/logger.py`)

- 自动创建 `log/` 目录
- 2MB 文件大小轮转
- 保留最近 10 个日志文件
- 自动清理超过 7 天的旧日志

**使用示例**:

```python
from src.core.logger import logger

logger.info("应用启动")
logger.debug("调试信息: {}", value)
logger.warning("警告: {}", message)
logger.error("错误: {}", error)
```

### 2. 配置管理组件 (`src/core/config.py`)

- 支持 `.ini` 配置文件读取
- 支持环境变量覆盖
- 提供默认值支持

**使用示例**:

```python
from src.core.config import Config

# 带默认值获取
db_host = Config.get("database.host", "localhost")
db_port = Config.get("database.port", 3306)
debug_mode = Config.get("app.debug", False)

# 直接获取
app_name = Config.get("app.name")
```

### 3. 线程池组件 (`src/utils/async_helper.py`)

- 基于 `ThreadPoolExecutor` 实现
- 默认使用 CPU 核心数 × 2 作为工作线程数
- 支持异步执行和回调函数

**使用示例**:

```python
from src.utils.async_helper import AsyncHelper

# 异步执行
future = AsyncHelper.run_async(heavy_task, data)
result = future.result()

# 带回调执行
def on_complete(result):
    print(f"任务完成: {result}")

AsyncHelper.run_with_callback(heavy_task, on_complete, data)

# 关闭线程池
AsyncHelper.shutdown(wait=True)
```

### 4. 加密服务 (`src/services/encryption/encryption_service.py`)

- 基于 Fernet (AES-128-CBC + HMAC-SHA256) 对称加密
- 密钥存储在 `config/config.yaml` 的 `encryption.salt` 字段
- 支持密钥生成、明文加密、密文解密
- 密文以 `gAAAAAB` 开头，系统自动识别

**使用示例**:

```python
from src.services.encryption.encryption_service import EncryptionService

# 加密服务实例（单例）
svc = EncryptionService()

# 加密明文
ciphertext = svc.encrypt("my_password")

# 解密密文
plaintext = svc.decrypt(ciphertext)

# 生成新密钥
new_key = EncryptionService.generate_key()
```

### 5. 数据源管理 (`src/services/datasource/datasource_manager.py`)

- 数据源配置独立存储在 `config/datasource_list.json`
- 支持多环境 (dev/test/prod) 和中英文环境映射
- 自动解密 Fernet 密文密码
- 向后兼容：若 datasource_list.json 不存在，回退到 config.yaml

**使用示例**:

```python
from src.services.datasource.datasource_manager import DataSourceManager

# 数据源管理器实例（单例）
mgr = DataSourceManager()

# 获取数据源名称列表（所有环境）
all_names = mgr.list_datasources()

# 按环境筛选（支持中文：开发/测试/现网）
dev_names = mgr.list_datasources("dev")

# 获取数据源连接配置（含解密密码）
config = mgr.get_connection_config("default")

# 获取数据源详情（不含密码）
safe_info = mgr.get_datasource_safe("default")
```

## 项目结构

```
src/
├── __init__.py         # 统一导出接口
├── api/                # API层
│   ├── http/           # REST HTTP API
│   │   ├── app.py              # 统一 HTTP 服务（port 28310）
│   │   ├── mysql_http.py       # MySQL + DataSource HTTP API
│   │   ├── common_http.py     # 加密 + 文件扫描 HTTP API
│   │   └── datasource_http.py # DataSource HTTP API（独立挂载）
│   └── mcp/            # MCP Server (streamable-http)
│       ├── mysql_mcp.py      # MySQL MCP (port 28311, 含数据源管理)
│       └── common_mcp.py    # Common MCP (port 28313, 含加解密+文件扫描)
├── core/               # 核心配置
│   ├── config.py       # 配置管理
│   ├── encryption.py   # 加密便捷接口
│   └── logger.py       # 日志组件
├── services/           # Service层
│   ├── encryption/     # 加密服务
│   │   └── encryption_service.py  # Fernet 加密核心
│   ├── datasource/     # 数据源管理
│   │   ├── datasource_manager.py  # 数据源管理器
│   │   └── migration.py           # 数据源迁移 CLI
│   ├── mysql/          # MySQL 服务
│   │   └── connection_manager.py  # 连接管理（支持数据源）
│   └── file_scanner/   # 文件扫描服务
├── utils/             # 工具类
│   └── async_helper.py # 线程池
└── launcher.py        # 统一启动器

config/
├── config.yaml            # 主配置文件
├── datasource_list.json   # 数据源配置（独立）
└── .env.example          # 环境变量示例

tests/
├── unit/
└── integration/
```

## 快速开始

### 安装

```bash
# 克隆项目
git clone https://github.com/example/my-app.git
cd my-app

# 安装依赖（开发模式）
pip install -e ".[dev]"
```

### 配置

1. 复制配置文件模板:

```bash
cp .env.example .env
```

2. 编辑 `.env` 或 `config/config.yaml` 填入实际配置值

3. 配置加密密钥（首次使用需生成）:

```bash
# 生成 Fernet 密钥
python -m src.services.datasource.migration --generate-key
```

4. 迁移数据源配置（将 config.yaml 中的 MySQL 配置迁移到 datasource_list.json）:

```bash
# 预览迁移（dry-run 模式）
python -m src.services.datasource.migration --dry-run

# 执行迁移
python -m src.services.datasource.migration
```

### 运行

```bash
# 启动所有服务（MCP + REST HTTP）
python -m src.launcher
```

服务端口分配：
- REST HTTP (统一): `http://127.0.0.1:28310`
- MySQL MCP (含数据源管理): `http://127.0.0.1:28311/mcp`
- Common MCP (含加解密+文件扫描): `http://127.0.0.1:28313/mcp`

### API 使用示例

```bash
# 加密明文
curl -X POST http://127.0.0.1:28310/api/encryption/encrypt \
  -H "Content-Type: application/json" \
  -d '{"plaintext": "my_password"}'

# 解密密文
curl -X POST http://127.0.0.1:28310/api/encryption/decrypt \
  -H "Content-Type: application/json" \
  -d '{"ciphertext": "gAAAAAB..."}'

# 查询数据源列表
curl "http://127.0.0.1:28310/api/datasource/list"

# 按环境筛选数据源
curl "http://127.0.0.1:28310/api/datasource/list?environment=dev"

# 查询数据源详情
curl "http://127.0.0.1:28310/api/datasource/detail/default"
```

## 开发

### 运行测试

```bash
pytest tests/
```

### 代码格式化

```bash
black src/
isort src/
```

### 类型检查

```bash
mypy src/
```

## 许可证

MIT License
