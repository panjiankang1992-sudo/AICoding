"""
核心模块

包含日志、配置、安全、平台适配等基础设施组件
"""

from src.core.logger import logger
from src.core.config import Config
from src.core.platform import (
    is_wsl,
    is_windows,
    is_windows_or_wsl,
    get_platform_suffix,
    get_platform_name,
    to_platform_path,
    to_windows_path,
    resolve_executable_path,
    get_default_transfer_dir,
    get_scan_dirs_for_platform,
)

__all__ = [
    "logger",
    "Config",
    "is_wsl",
    "is_windows",
    "is_windows_or_wsl",
    "get_platform_suffix",
    "get_platform_name",
    "to_platform_path",
    "to_windows_path",
    "resolve_executable_path",
    "get_default_transfer_dir",
    "get_scan_dirs_for_platform",
]
