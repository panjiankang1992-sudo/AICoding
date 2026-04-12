# MCP Tool Contract: PikPak云盘管理

## 工具概述
本合约定义了PikPak云盘管理功能的MCP（Model Context Protocol）接口，提供对PikPak云存储的编程访问能力。

## 工具列表

### 1. pikpak_list_files
**功能**: 列出云盘目录中的文件和文件夹

**请求参数**:
```json
{
  "type": "object",
  "properties": {
    "path": {
      "type": "string",
      "description": "云盘目录路径，为空则查看根目录",
      "default": "/"
    }
  },
  "required": []
}
```

**响应格式**:
```json
{
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean",
      "description": "操作是否成功"
    },
    "files": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {"type": "string", "description": "文件/文件夹ID"},
          "name": {"type": "string", "description": "名称"},
          "type": {"type": "string", "enum": ["file", "folder"], "description": "类型"},
          "size": {"type": "integer", "description": "大小（字节），文件夹为0"},
          "modified_time": {"type": "string", "description": "修改时间（ISO 8601格式）"}
        }
      }
    },
    "error": {
      "type": "string",
      "description": "错误信息（如果有）"
    }
  }
}
```

---

### 2. pikpak_get_file_details
**功能**: 获取指定路径文件/文件夹的详细信息

**请求参数**:
```json
{
  "type": "object",
  "properties": {
    "path": {
      "type": "string",
      "description": "云盘文件/文件夹路径",
      "minLength": 1
    }
  },
  "required": ["path"]
}
```

**响应格式**:
```json
{
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean",
      "description": "操作是否成功"
    },
    "details": {
      "type": "object",
      "properties": {
        "id": {"type": "string", "description": "文件/文件夹ID"},
        "name": {"type": "string", "description": "名称"},
        "path": {"type": "string", "description": "完整路径"},
        "type": {"type": "string", "enum": ["file", "folder"], "description": "类型"},
        "size": {"type": "integer", "description": "大小（字节）"},
        "mime_type": {"type": "string", "description": "MIME类型"},
        "created_time": {"type": "string", "description": "创建时间（ISO 8601格式）"},
        "modified_time": {"type": "string", "description": "修改时间（ISO 8601格式）"}
      }
    },
    "error": {
      "type": "string",
      "description": "错误信息（如果有）"
    }
  }
}
```

---

### 3. pikpak_move_item
**功能**: 移动云盘中的文件或文件夹

**请求参数**:
```json
{
  "type": "object",
  "properties": {
    "source_path": {
      "type": "string",
      "description": "源路径",
      "minLength": 1
    },
    "destination_path": {
      "type": "string",
      "description": "目标路径",
      "minLength": 1
    }
  },
  "required": ["source_path", "destination_path"]
}
```

**响应格式**:
```json
{
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean",
      "description": "操作是否成功"
    },
    "message": {
      "type": "string",
      "description": "操作结果消息"
    },
    "error": {
      "type": "string",
      "description": "错误信息（如果有）"
    }
  }
}
```

---

### 4. pikpak_delete_item
**功能**: 删除云盘中的文件或文件夹

**请求参数**:
```json
{
  "type": "object",
  "properties": {
    "path": {
      "type": "string",
      "description": "要删除的文件/文件夹路径",
      "minLength": 1
    }
  },
  "required": ["path"]
}
```

**响应格式**:
```json
{
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean",
      "description": "操作是否成功"
    },
    "message": {
      "type": "string",
      "description": "操作结果消息"
    },
    "error": {
      "type": "string",
      "description": "错误信息（如果有）"
    }
  }
}
```

---

### 5. pikpak_cloud_download
**功能**: 使用PikPak云下载能力下载链接内容

**请求参数**:
```json
{
  "type": "object",
  "properties": {
    "urls": {
      "type": "array",
      "items": {
        "type": "string",
        "format": "uri",
        "description": "要下载的链接列表"
      },
      "minItems": 1
    },
    "destination_folder": {
      "type": "string",
      "description": "云盘下载目录，为空则使用默认目录(/My Pack)",
      "default": "/My Pack"
    }
  },
  "required": ["urls"]
}
```

**响应格式**:
```json
{
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean",
      "description": "操作是否成功"
    },
    "added_tasks": {
      "type": "array",
      "items": {
        "type": "string",
        "description": "已添加的下载任务ID"
      },
      "description": "已成功添加的下载任务"
    },
    "failed_urls": {
      "type": "array",
      "items": {
        "type": "string",
        "format": "uri"
      },
      "description": "添加失败的URL列表"
    },
    "error": {
      "type": "string",
      "description": "错误信息（如果有）"
    }
  }
}
```

---

### 6. pikpak_sync_to_local
**功能**: 将云盘内容异步同步到本地

**请求参数**:
```json
{
  "type": "object",
  "properties": {
    "cloud_path": {
      "type": "string",
      "description": "云盘路径",
      "minLength": 1
    },
    "local_path": {
      "type": "string",
      "description": "本地路径",
      "minLength": 1
    }
  },
  "required": ["cloud_path", "local_path"]
}
```

**响应格式**:
```json
{
  "type": "object",
  "properties": {
    "success": {
      "type": "boolean",
      "description": "操作是否成功启动"
    },
    "task_id": {
      "type": "string",
      "description": "同步任务ID"
    },
    "message": {
      "type": "string",
      "description": "操作结果消息"
    },
    "error": {
      "type": "string",
      "description": "错误信息（如果有）"
    }
  }
}
```

## 错误处理规范

### 标准错误码
- `INVALID_PATH`: 提供的路径无效或不存在
- `PERMISSION_DENIED`: 没有执行操作的权限
- `ROOT_DELETE_ATTEMPT`: 尝试删除根目录
- `NETWORK_ERROR`: 网络连接问题
- `AUTHENTICATION_FAILED`: 认证失败
- `RCLONE_ERROR`: rclone 命令执行失败
- `CONNECTION_TIMEOUT`: 连接超时
- `INSUFFICIENT_SPACE`: 存储空间不足（对于下载操作）

### 重试策略
- 对于临时性错误（网络超时、服务器暂时不可用）进行重试
- 对于永久性错误（权限不足、路径无效）不进行重试
- 默认重试次数为10次，指数退避策略