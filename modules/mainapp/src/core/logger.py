"""
全局日志组件

提供全局日志功能，开发者只需导入即可使用。
日志自动写入项目根目录的 log/ 文件夹下。

功能特性:
- 自动创建 log/ 目录
- 2MB 文件大小轮转
- 保留最近 10 个日志文件
- 自动清理超过 7 天的旧日志

使用示例:
    from src.core.logger import logger
    logger.info("应用启动")
    logger.debug("调试信息: {}", value)
    logger.warning("警告: {}", message)
    logger.error("错误: {}", error)
"""

from __future__ import annotations

import os
import sys
import time
import logging
from logging.handlers import RotatingFileHandler
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import override
else:
    def override(f):
        return f


# ------------------------------------------------------------------------------
# 配置常量
# ------------------------------------------------------------------------------

# 日志文件最大大小: 2MB
LOG_MAX_BYTES = 2 * 1024 * 1024

# 保留的日志文件数量
LOG_BACKUP_COUNT = 10

# 日志文件保留天数
LOG_RETENTION_DAYS = 7

# 默认日志级别
DEFAULT_LOG_LEVEL = "INFO"

# 日志目录名称
LOG_DIR_NAME = "log"

# 主日志文件名
LOG_FILE_NAME = "app.log"


# ------------------------------------------------------------------------------
# 全局日志器
# ------------------------------------------------------------------------------

# 全局 logger 实例，延迟初始化
_logger: logging.Logger | None = None


def _get_project_root() -> str:
    """
    获取项目根目录

    查找逻辑:
    1. 检查 PROJECT_ROOT 环境变量
    2. 向上查找 src/ 或 pyproject.toml
    3. 回退到脚本所在目录

    Returns:
        项目根目录路径
    """
    # 优先使用环境变量指定的根目录
    if "PROJECT_ROOT" in os.environ:
        return os.environ["PROJECT_ROOT"]

    # 尝试向上查找项目根目录
    current = os.path.dirname(os.path.abspath(__file__))

    # 从 src/core/logger.py 向上两级到项目根目录
    for _ in range(3):
        parent = os.path.dirname(current)
        if os.path.exists(os.path.join(parent, "pyproject.toml")) or os.path.exists(
            os.path.join(parent, "src")
        ):
            return parent
        current = parent

    # 回退到脚本所在目录
    return os.path.dirname(os.path.abspath(__file__))


def _get_log_dir() -> str:
    """
    获取日志目录路径

    优先使用 LOG_DIR 环境变量，否则使用项目根目录下的 log/ 目录

    Returns:
        日志目录的绝对路径
    """
    if "LOG_DIR" in os.environ:
        return os.environ["LOG_DIR"]

    project_root = _get_project_root()
    return os.path.join(project_root, LOG_DIR_NAME)


def _ensure_log_dir() -> None:
    """
    确保日志目录存在

    如果日志目录不存在，则自动创建
    """
    log_dir = _get_log_dir()
    if not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)


def _cleanup_old_logs() -> None:
    """
    清理过期的日志文件

    删除修改时间超过 LOG_RETENTION_DAYS 天的日志文件
    在写入日志时由 do_nothing handler 触发
    """
    log_dir = _get_log_dir()
    if not os.path.exists(log_dir):
        return

    current_time = time.time()
    cutoff_time = current_time - LOG_RETENTION_DAYS * 86400  # 7天 = 7 * 24 * 60 * 60 秒

    try:
        for filename in os.listdir(log_dir):
            # 只处理主日志文件的轮转文件 (app.log.1, app.log.2, ...)
            if not filename.startswith(LOG_FILE_NAME) or filename == LOG_FILE_NAME:
                continue

            filepath = os.path.join(log_dir, filename)
            if not os.path.isfile(filepath):
                continue

            # 检查文件修改时间
            file_mtime = os.path.getmtime(filepath)
            if file_mtime < cutoff_time:
                try:
                    os.remove(filepath)
                except OSError:
                    pass  # 忽略删除失败
    except OSError:
        pass  # 忽略遍历目录失败


def _get_log_level() -> int:
    """
    获取日志级别

    优先从环境变量 LOG_LEVEL 读取，否则使用默认值 INFO

    Returns:
        logging 模块的日志级别
    """
    level_str = os.environ.get("LOG_LEVEL", DEFAULT_LOG_LEVEL).upper()
    level = getattr(logging, level_str, None)
    if level is None:
        level = logging.INFO
    return level


def _create_logger() -> logging.Logger:
    """
    创建并配置全局日志器

    配置内容:
    - 使用 RotatingFileHandler 实现文件轮转
    - 控制台输出使用 StreamHandler
    - 统一的日志格式

    Returns:
        配置好的 logger 实例
    """
    global _logger

    # 如果已初始化，直接返回
    if _logger is not None:
        return _logger

    # 确保日志目录存在
    _ensure_log_dir()

    # 创建 logger
    logger_instance = logging.getLogger("my_app")
    logger_instance.setLevel(_get_log_level())

    # 避免重复添加 handler
    if logger_instance.handlers:
        _logger = logger_instance
        return _logger

    # 日志格式
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 文件 handler - 带轮转功能
    log_path = os.path.join(_get_log_dir(), LOG_FILE_NAME)
    file_handler = RotatingFileHandler(
        filename=log_path,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(_get_log_level())
    file_handler.setFormatter(formatter)
    logger_instance.addHandler(file_handler)

    # 控制台 handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(_get_log_level())
    console_handler.setFormatter(formatter)
    logger_instance.addHandler(console_handler)

    # 添加一个 do_nothing handler 用于触发旧日志清理
    class CleanupHandler(logging.Handler):
        """仅用于触发旧日志清理的 handler"""

        @override
        def emit(self, record: logging.LogRecord) -> None:
            _cleanup_old_logs()

    cleanup_handler = CleanupHandler()
    logger_instance.addHandler(cleanup_handler)

    _logger = logger_instance
    return _logger


# ------------------------------------------------------------------------------
# 公开接口
# ------------------------------------------------------------------------------


def __getattr__(name: str):
    """
    延迟初始化 logger

    当访问 logger 属性时，自动创建并返回全局 logger 实例
    """
    if name == "logger":
        return _create_logger()
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")


# 为了方便直接导入，提供模块级别的 logger
logger = _create_logger()
