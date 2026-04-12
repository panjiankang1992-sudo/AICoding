"""
PikPak云盘管理工具包主入口

此模块提供了对PikPak云盘各种操作的统一访问接口，
包括目录查看、文件管理、云下载和同步功能。
"""

from .func.pikpak_operations import PikPakOperations
from .func.file_sync_manager import FileSyncManager
from .func.rclone_adapter import RCloneAdapter
from .func.exceptions import *


__version__ = "1.0.0"
__author__ = "AI Agent"

# 模块导出列表
__all__ = [
    # 核心类
    "PikPakOperations",
    "FileSyncManager",
    "RCloneAdapter",

    # 异常类
    "PikPakException",
    "InvalidPathError",
    "AuthenticationError",
    "PermissionError",
    "NetworkError",
    "ConnectionTimeoutError",
    "RetryLimitExceededError",
    "RCloneError",
    "InsufficientSpaceError",
    "FileNotFoundError",

]