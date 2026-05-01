"""
跨平台路径适配模块

提供平台检测、路径转换和平台感知配置解析功能，
使项目在 Windows 和 WSL (Windows Subsystem for Linux) 上均可运行。

核心功能:
- is_wsl(): 检测当前是否运行在 WSL 环境
- is_windows(): 检测当前是否运行在 Windows 环境
- to_platform_path(): 将 Windows 路径自动转换为当前平台路径
- to_windows_path(): 将路径转换为 Windows 格式
- get_platform_config_key(): 获取当前平台的配置键后缀

配置约定:
- config.yaml 中可使用 {key}_win 和 {key}_wsl 后缀指定平台特有值
- Config.get() 会自动选择当前平台对应的配置

使用示例:
    from src.core.platform import is_wsl, to_platform_path, get_platform_suffix

    if is_wsl():
        print("运行在 WSL 环境")

    # 路径转换: D:/software/rclone/rclone.exe → /mnt/d/software/rclone/rclone
    local_path = to_platform_path("D:/software/rclone/rclone.exe")
"""

from __future__ import annotations

import os
import re
import sys
from functools import lru_cache


# ------------------------------------------------------------------------------
# 平台检测
# ------------------------------------------------------------------------------


@lru_cache(maxsize=1)
def is_wsl() -> bool:
    """
    检测当前是否运行在 WSL (Windows Subsystem for Linux) 环境

    通过检查 /proc/version 文件中是否包含 "Microsoft" 或 "WSL" 关键字来判断。
    该结果会被缓存，不会重复检测。

    Returns:
        True 如果运行在 WSL 环境，False 其他情况
    """
    if sys.platform != "linux":
        return False

    try:
        with open("/proc/version", "r", encoding="utf-8", errors="replace") as f:
            version_info = f.read().lower()
            return "microsoft" in version_info or "wsl" in version_info
    except (FileNotFoundError, PermissionError):
        return False


@lru_cache(maxsize=1)
def is_windows() -> bool:
    """
    检测当前是否运行在 Windows 环境

    注意: WSL 环境下此函数返回 False，因为 WSL 的 sys.platform 为 'linux'。
    如果需要判断"是否在 Windows 或 WSL 上"，请使用 is_windows_or_wsl()。

    Returns:
        True 如果运行在 Windows 环境，False 其他情况
    """
    return sys.platform == "win32"


def is_windows_or_wsl() -> bool:
    """
    检测当前是否运行在 Windows 或 WSL 环境

    Returns:
        True 如果运行在 Windows 或 WSL 环境
    """
    return is_windows() or is_wsl()


@lru_cache(maxsize=1)
def get_platform_suffix() -> str:
    """
    获取当前平台的配置键后缀

    用于在 config.yaml 中选择平台特定的配置项。

    Returns:
        "_win" 表示 Windows 环境
        "_wsl" 表示 WSL 环境
        "" 表示其他 Linux/macOS 环境

    使用示例:
        # config.yaml 中:
    # rclone:
    #   http_url: "http://127.0.0.1:29314"  # 默认值
    #   http_url_win: "http://127.0.0.1:29314"  # Windows
    #   http_url_wsl: "http://host.docker.internal:29314"  # WSL

        suffix = get_platform_suffix()  # e.g., "_win"
        key = f"rclone.http_url{suffix}"  # e.g., "rclone.http_url_win"
    """
    if is_windows():
        return "_win"
    elif is_wsl():
        return "_wsl"
    else:
        return ""


def get_platform_name() -> str:
    """
    获取当前平台的可读名称

    Returns:
        "windows", "wsl", "linux", "macos" 等
    """
    if is_windows():
        return "windows"
    elif is_wsl():
        return "wsl"
    elif sys.platform == "darwin":
        return "macos"
    elif sys.platform == "linux":
        return "linux"
    else:
        return sys.platform


# ------------------------------------------------------------------------------
# 路径转换
# ------------------------------------------------------------------------------


# Windows 盘符路径正则: D:/path 或 D:\path 或 D:\path\to\file
_WINDOWS_DRIVE_PATH = re.compile(r"^([A-Za-z]):[/\\](.*)$")


def to_platform_path(path: str) -> str:
    """
    将 Windows 风格路径转换为当前平台适用的路径

    在 WSL 环境下:
        D:/software/rclone/rclone.exe → /mnt/d/software/rclone/rclone
        C:\\Users\\test\\file.txt → /mnt/c/Users/test/file.txt

    在 Windows 环境下:
        路径保持不变，仅统一分隔符

    在 Linux/macOS 环境下:
        Windows 盘符路径无法使用，会发出警告

    Args:
        path: 输入路径（通常是 Windows 格式）

    Returns:
        转换后的平台路径
    """
    if not path:
        return path

    if is_windows():
        # Windows: 统一使用正斜杠（Windows 也支持正斜杠）
        return path.replace("\\", "/")

    match = _WINDOWS_DRIVE_PATH.match(path)
    if match:
        drive_letter = match.group(1).lower()
        rest_path = match.group(2).replace("\\", "/")

        if is_wsl():
            # WSL: D:/software/rclone/rclone.exe → /mnt/d/software/rclone/rclone
            return f"/mnt/{drive_letter}/{rest_path}"
        else:
            # 非 WSL 的 Linux/macOS 遇到 Windows 路径，无法直接使用
            # 发出警告，不做转换，让调用方决定如何处理
            import logging
            logging.getLogger(__name__).warning(
                f"检测到 Windows 路径 '{path}'，但当前平台不支持 Windows 盘符路径"
            )
            return path

    # 非 Windows 盘符路径，直接返回（已统一分隔符）
    return path.replace("\\", "/")


def to_windows_path(path: str) -> str:
    """
    将路径转换为 Windows 风格

    主要是 WSL 路径转 Windows 路径:
        /mnt/d/software/rclone/rclone → D:/software/rclone/rclone

    Args:
        path: 输入路径

    Returns:
        Windows 风格路径
    """
    if not path:
        return path

    # WSL 路径 → Windows 路径
    wsl_mount_match = re.match(r"^/mnt/([a-z])/(.*)$", path)
    if wsl_mount_match:
        drive_letter = wsl_mount_match.group(1).upper()
        rest_path = wsl_mount_match.group(2)
        return f"{drive_letter}:/{rest_path}"

    # Windows 路径: 统一分隔符
    if _WINDOWS_DRIVE_PATH.match(path):
        return path.replace("\\", "/")

    return path.replace("\\", "/")


def resolve_executable_path(config_path: str, fallback_names: list[str] | None = None) -> str:
    """
    解析可执行文件路径，支持跨平台适配

    优先级:
    1. 如果配置路径对应的平台路径可执行，直接返回
    2. 在 PATH 中查找 fallback_names 中的命令
    3. 返回配置路径的平台适配版本

    Args:
        config_path: 配置中的可执行文件路径（可能是 Windows 格式）
        fallback_names: 在 PATH 中查找的命令名列表，默认为 None

    Returns:
        可用的可执行文件路径
    """
    # 转换为当前平台路径
    platform_path = to_platform_path(config_path)

    # 检查执行权限（非 Windows 环境下检查）
    if os.path.isfile(platform_path) and (is_windows() or os.access(platform_path, os.X_OK)):
        return platform_path

    # 在 PATH 中查找
    if fallback_names:
        for name in fallback_names:
            found = _which(name)
            if found:
                return found

    # 返回平台适配路径（可能不存在，由调用方处理错误）
    return platform_path


def _which(command: str) -> str | None:
    """
    跨平台的 which/where 命令

    Args:
        command: 要查找的命令名

    Returns:
        命令的完整路径，如果找不到返回 None
    """
    import shutil

    result = shutil.which(command)
    return result


# ------------------------------------------------------------------------------
# 便捷函数
# ------------------------------------------------------------------------------


def get_default_transfer_dir() -> str:
    """
    获取默认传输目录

    在 Windows 下: D:/Transfer/
    在 WSL 下: /mnt/d/Transfer/

    Returns:
        默认传输目录路径
    """
    if is_windows():
        # Windows: 检查 D 盘是否可用
        if os.path.isdir("D:/"):
            return "D:/Transfer"
        # D 盘不存在，使用用户下载目录
        return os.path.join(os.path.expanduser("~"), "Downloads")
    elif is_wsl():
        # WSL: 映射 D 盘
        if os.path.isdir("/mnt/d/"):
            return "/mnt/d/Transfer"
        return os.path.join(os.path.expanduser("~"), "Downloads")
    else:
        # Linux/macOS
        return os.path.join(os.path.expanduser("~"), "Downloads")


def get_scan_dirs_for_platform(scan_dirs: list[str]) -> list[str]:
    """
    根据当前平台转换扫描目录列表

    将 Windows 格式的扫描目录路径转换为当前平台适用的路径。

    Args:
        scan_dirs: 原始扫描目录列表（可能包含 Windows 路径）

    Returns:
        当前平台适用的扫描目录列表，仅包含存在的目录
    """
    result = []
    for dir_path in scan_dirs:
        platform_path = to_platform_path(dir_path)
        # 检查路径是否存在，不存在时发出警告但仍加入列表
        if not os.path.isdir(platform_path):
            from src.core.logger import logger
            logger.warning(f"扫描目录不存在: {platform_path} (原始路径: {dir_path})")
        result.append(platform_path)
    return result