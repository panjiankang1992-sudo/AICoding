# PikPak云盘管理工具

PikPak云盘管理工具是一个Python库，提供了对PikPak云存储的高级操作功能，包括目录浏览、文件管理、云下载和同步等。该工具通过rclone与PikPak云存储进行交互，并提供MCP（Model Context Protocol）接口供AI模型调用。

## 功能特性

1. **目录查看** - 列出云盘中的文件和文件夹
2. **文件详情** - 获取文件/文件夹的详细信息
3. **文件管理** - 移动和删除文件/文件夹
4. **云下载** - 通过链接添加下载任务
5. **同步功能** - 将云盘内容同步到本地
6. **批量操作** - 支持并发处理多个任务
7. **错误处理** - 带重试机制的错误处理
8. **日志记录** - 详细的日志记录和轮转（使用项目通用日志系统）

## 系统要求

- Python 3.9+
- rclone
- 已配置的PikPak rclone远程

## 配置

该工具使用项目中的通用配置管理系统，配置信息存储在：

- 公共配置: `config/config.json`
- PikPak特定配置: `config/pikpak/pikpak_config.json`

配置选项包括：
- `rclone_path`: rclone可执行文件路径
- `remote_name`: rclone远程名称（默认: mypikpak）
- `default_cloud_dir`: 默认云盘目录（默认: /）
- `max_concurrent_transfers`: 最大并发传输数（默认: 5）
- `max_retries`: 重试次数（默认: 10）
- `backup_dir`: 备份目录（默认: /backup）

## 日志

该工具使用项目中的通用日志系统，日志文件位于：
- 主日志: `logs/app.log`
- PikPak专用日志: `logs/pikpak_tools.log`

日志系统支持2MB轮转，最多保留10个备份文件。

## 使用示例

### 基础操作

```python
from custom_mcp.pikpak import PikPakOperations, ConfigHandler

# 初始化操作对象
config = ConfigHandler()
pikpak_ops = PikPakOperations(config)

# 列出根目录文件
files = pikpak_ops.list_files("/")
print(f"根目录有 {len(files)} 个项目")

# 获取文件详情
details = pikpak_ops.get_file_details("/some/file.txt")
print(f"文件大小: {details['size']} 字节")

# 移动文件
result = pikpak_ops.move_item("/source/file.txt", "/destination/file.txt")
print(result["message"])

# 删除文件
result = pikpak_ops.delete_item("/path/to/delete")
print(result["message"])
```

### 云下载

```python
# 添加下载任务
urls = ["https://example.com/file1.zip", "magnet:?xt=..."]
result = pikpak_ops.cloud_download(urls, "/Downloads/")
print(result["message"])
```

### 同步管理

```python
from custom_mcp.pikpak import FileSyncManager

# 初始化同步管理器
sync_manager = FileSyncManager(config)

# 同步单个项目
result = sync_manager.sync_to_local("/cloud/path", "D:/local/path")
print(f"任务ID: {result['task_id']}")

# 批量同步
sync_pairs = [
    {"cloud_path": "/cloud/doc1.pdf", "local_path": "D:/local/doc1.pdf"},
    {"cloud_path": "/cloud/doc2.pdf", "local_path": "D:/local/doc2.pdf"}
]
batch_result = sync_manager.sync_multiple_items(sync_pairs)
print(f"批量同步完成: {batch_result['successful_tasks']}/{batch_result['total_tasks']}")
```

### MCP工具使用

所有功能都可通过MCP工具接口调用：

```python
from custom_mcp.pikpak.tools import (
    pikpak_list_files,
    pikpak_get_file_details,
    pikpak_move_item,
    pikpak_delete_item,
    pikpak_cloud_download,
    pikpak_sync_to_local
)

# 列出文件
params = {"path": "/Documents/"}
result = pikpak_list_files(params)
print(result)

# 移动文件
params = {
    "source_path": "/old/location/file.txt",
    "destination_path": "/new/location/file.txt"
}
result = pikpak_move_item(params)
print(result)
```

## 错误处理

系统提供详细的错误处理机制：

- **临时性错误**（网络超时、服务器暂时不可用）会自动重试
- **永久性错误**（无效路径、权限不足）不会重试
- 默认重试次数为10次，采用指数退避策略

## 架构设计

```
mcp/
└── pikpak/
    ├── __init__.py
    ├── pikpak_operations.py         # 核心PikPak操作实现
    ├── rclone_adapter.py            # rclone集成层
    ├── file_sync_manager.py         # 异步文件同步管理器
    ├── exceptions.py                # 异常定义
    ├── utils/
    │   ├── logger.py               # 日志模块（使用项目通用日志）
    │   └── config_handler.py       # 配置管理（使用项目通用配置）
    └── tools/
        ├── list_files_tool.py      # 列表文件MCP工具
        ├── file_details_tool.py    # 文件详情MCP工具
        ├── move_file_tool.py       # 移动文件MCP工具
        ├── delete_file_tool.py     # 删除文件MCP工具
        ├── cloud_download_tool.py  # 云下载MCP工具
        └── sync_local_tool.py      # 本地同步MCP工具
```

## 开发

### 添加新功能

1. 在 `pikpak_operations.py` 中实现核心功能
2. 创建相应的MCP工具在 `tools/` 目录下
3. 更新配置和文档

### 测试

所有功能都应有对应的测试用例，确保与MCP接口的兼容性。

## 许可证

MIT License