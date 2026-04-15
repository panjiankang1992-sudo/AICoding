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

## 项目结构

```
src/
├── __init__.py         # 统一导出接口
├── api/                # API层
│   ├── v1/
│   │   ├── user.py
│   │   └── order.py
│   └── deps.py
├── core/               # 核心配置
│   ├── config.py       # 配置管理
│   ├── logger.py       # 日志组件
│   └── security.py
├── domain/             # 领域层
│   ├── entities.py
│   └── events.py
├── services/           # Service层
│   ├── user_service.py
│   └── order_service.py
├── repositories/       # Repository层
│   ├── base.py
│   └── user_repo.py
├── utils/             # 工具类
│   └── async_helper.py # 线程池
└── tasks/             # 异步任务
    └── email_tasks.py

config/
├── config.ini          # 配置文件
└── .env.example       # 环境变量示例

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

2. 编辑 `.env` 或 `config/config.ini` 填入实际配置值

### 运行

```python
from src.core.logger import logger
from src.core.config import Config
from src.utils.async_helper import AsyncHelper

# 记录日志
logger.info("应用启动")

# 读取配置
debug = Config.get("app.debug", False)

# 异步执行任务
AsyncHelper.run_async(lambda: print("Hello"))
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
