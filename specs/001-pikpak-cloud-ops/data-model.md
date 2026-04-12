# Data Model: PikPak云盘管理功能

## 核心实体

### 1. CloudFile（云文件）
- **属性**:
  - id: str (唯一标识符)
  - name: str (文件名)
  - path: str (完整路径)
  - size: int (文件大小，字节)
  - type: str (文件类型: 'file' 或 'folder')
  - created_time: datetime (创建时间)
  - modified_time: datetime (修改时间)
  - mime_type: str (MIME 类型)
  - parent_id: str (父目录ID)

### 2. SyncTask（同步任务）
- **属性**:
  - task_id: str (任务ID)
  - source_path: str (源路径)
  - destination_path: str (目标路径)
  - status: str (状态: 'pending', 'running', 'completed', 'failed')
  - progress: float (进度百分比 0.0-1.0)
  - start_time: datetime (开始时间)
  - end_time: datetime (结束时间)
  - error_message: Optional[str] (错误信息，如果有的话)

### 3. DownloadTask（下载任务）
- **属性**:
  - task_id: str (任务ID)
  - url: str (下载链接)
  - destination_folder: str (目标文件夹)
  - status: str (状态: 'pending', 'downloading', 'completed', 'failed')
  - file_info: Optional[dict] (下载文件信息)
  - created_time: datetime (创建时间)

## 关系

### CloudFile -> CloudFile (父子关系)
- 一个文件/文件夹可以有多个子文件/文件夹
- 文件夹通过 parent_id 引用其父文件夹

### SyncTask -> CloudFile (关联关系)
- 一个同步任务操作一个或多个云文件
- 同步任务记录源和目标的文件引用

### DownloadTask -> CloudFile (结果关系)
- 下载任务完成后创建新的云文件条目

## 验证规则

### CloudFile 验证
- name 不能为空
- path 必须是有效的路径格式
- type 必须是 'file' 或 'folder'
- size 必须 >= 0

### SyncTask 验证
- source_path 和 destination_path 不能为空
- status 必须是允许值之一
- progress 必须在 0.0-1.0 范围内

### DownloadTask 验证
- url 必须是有效的 URL 格式
- destination_folder 不能为空

## 状态转换

### SyncTask 状态转换
pending → running → completed (成功)
pending → running → failed (失败)
running → failed (异常中断)

### DownloadTask 状态转换
pending → downloading → completed (成功)
pending → downloading → failed (失败)