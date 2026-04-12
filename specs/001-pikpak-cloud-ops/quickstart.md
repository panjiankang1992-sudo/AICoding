# Quickstart Guide: PikPak云盘管理功能

## 环境准备

### 1. 依赖安装
```bash
# 确保系统已安装 rclone
# 下载并配置 rclone 到系统 PATH
# 默认路径: D:\software\rclone\rclone.exe
```

### 2. 配置文件设置
```bash
# 创建配置目录
mkdir -p config/

# 创建主配置文件
cat > config/pikpak_config.json << EOF
{
  "rclone_path": "D:\\software\\rclone\\rclone.exe",
  "remote_name": "mypikpak",
  "default_download_dir": "/My Pack",
  "max_concurrent_transfers": 5,
  "retry_attempts": 10,
  "log_rotation_size": "2MB",
  "log_backup_count": 10
}
EOF
```

## 使用方法

### 1. 查看云盘目录

```python
from custom_mcp.pikpak.func.pikpak_operations import PikPakOperations

pikpak_ops = PikPakOperations()
files = pikpak_ops.list_files("/some/directory")  # 查看指定目录
files = pikpak_ops.list_files()  # 查看根目录
print(files)
```

### 2. 获取文件详情

```python
from custom_mcp.pikpak.func.pikpak_operations import PikPakOperations

pikpak_ops = PikPakOperations()
file_info = pikpak_ops.get_file_details("/path/to/file")
print(file_info)
```

### 3. 移动文件/文件夹

```python
from custom_mcp.pikpak.func.pikpak_operations import PikPakOperations

pikpak_ops = PikPakOperations()
result = pikpak_ops.move_item("/source/path", "/destination/path")
print(result)
```

### 4. 删除文件/文件夹

```python
from custom_mcp.pikpak.func.pikpak_operations import PikPakOperations

pikpak_ops = PikPakOperations()
result = pikpak_ops.delete_item("/path/to/delete")
print(result)
```

### 5. 云下载

```python
from custom_mcp.pikpak.func.pikpak_operations import PikPakOperations

pikpak_ops = PikPakOperations()
urls = ["https://example.com/file1.zip", "magnet:?xt=..."]
result = pikpak_ops.cloud_download(urls, "/download/directory")
print(result)
```

### 6. 同步文件到本地

```python
from custom_mcp.pikpak.func.file_sync_manager import FileSyncManager

sync_manager = FileSyncManager()
result = sync_manager.sync_to_local("/cloud/path", "D:/local/path")
print(result)
```

## MCP 工具集成

### 注册 MCP 工具
所有功能都通过以下 MCP 工具暴露：

- `pikpak_list_files`: 云盘目录查看
- `pikpak_get_file_details`: 文件详情获取
- `pikpak_move_item`: 文件/文件夹移动
- `pikpak_delete_item`: 文件/文件夹删除
- `pikpak_cloud_download`: 云下载
- `pikpak_sync_to_local`: 云盘到本地同步

### 示例调用
```python
# 通过 MCP 调用工具
{
  "type": "pikpak_list_files",
  "params": {
    "path": "/some/directory"
  }
}
```

## 配置选项

### 主要配置参数
- `rclone_path`: rclone 可执行文件路径
- `remote_name`: rclone 远程名称 (默认: mypikpak)
- `default_download_dir`: 默认下载目录 (默认: /My Pack)
- `max_concurrent_transfers`: 最大并发传输数 (默认: 5)
- `retry_attempts`: 重试次数 (默认: 10)
- `log_rotation_size`: 日志轮转大小 (默认: 2MB)
- `log_backup_count`: 日志备份数量 (默认: 10)

## 错误处理

### 常见错误
- `InvalidPathError`: 路径无效或不存在
- `AuthenticationError`: 认证失败
- `PermissionError`: 权限不足
- `NetworkError`: 网络连接问题
- `RetryLimitExceededError`: 重试次数超限

### 重试策略
- 仅对临时性错误进行重试（网络超时、服务器暂时不可用）
- 对永久性错误不进行重试（无效路径、权限不足）
- 默认重试次数为 10 次