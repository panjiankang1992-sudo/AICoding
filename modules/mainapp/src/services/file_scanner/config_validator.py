"""
文件扫描配置验证模块

验证 config.yaml 中 file_scanner 节点的配置合法性，
包括目录存在性、cron 表达式格式、必填字段等。
"""
from __future__ import annotations

import re
import os


from src.core.config import Config
from src.core.logger import logger
from src.core.platform import is_wsl, to_platform_path


# cron 表达式验证正则（5段：分 时 日 月 周）
# 每段支持: *, */N, N, N-M, N,M, N-M/O 等标准 cron 语法
_CRON_SEGMENT = r"(?:\*(?:/\d+)?|\d+(?:-\d+(?:/\d+)?)?(?:,\d+(?:-\d+(?:/\d+)?)?)*|\d+)"
_CRON_PATTERN = re.compile(
    rf"^{_CRON_SEGMENT}\s+{_CRON_SEGMENT}\s+{_CRON_SEGMENT}\s+{_CRON_SEGMENT}\s+{_CRON_SEGMENT}$"
)


def validate_file_scanner_config() -> tuple[bool, list[str]]:
    """
    验证 file_scanner 配置的合法性

    检查项:
    1. scan_dirs 是否为非空列表
    2. scan_dirs 中的路径是否存在（警告级别）
    3. cron 表达式格式是否合法
    4. enabled 是否为布尔值
    5. datasource 是否在 mysql 配置中（如指定）

    Returns:
        (is_valid, errors): 是否合法 和 错误信息列表
    """
    errors: list[str] = []

    # 1. 验证 scan_dirs
    scan_dirs = Config.get("file_scanner.scan_dirs", [])
    if not scan_dirs:
        errors.append("file_scanner.scan_dirs 未配置或为空")
    elif isinstance(scan_dirs, str):
        scan_dirs = [scan_dirs]

    if isinstance(scan_dirs, list):
        for d in scan_dirs:
            # 平台适配: 将路径转换为当前平台格式后再检查
            platform_d = to_platform_path(d) if is_wsl() else d
            if not os.path.isdir(platform_d):
                logger.warning(f"扫描目录不存在（启动时检查）: {platform_d} (原始: {d})")

    # 2. 验证 cron 表达式
    cron_expr = Config.get("file_scanner.cron", "0 2 * * *")
    if not isinstance(cron_expr, str) or not _CRON_PATTERN.match(cron_expr):
        errors.append(
            f"file_scanner.cron 表达式格式无效: '{cron_expr}' "
            f"(应为5段 cron 格式: 分 时 日 月 周)"
        )

    # 3. 验证 enabled
    enabled = Config.get("file_scanner.enabled", True)
    if not isinstance(enabled, bool):
        errors.append(
            f"file_scanner.enabled 应为布尔值，当前为: {type(enabled).__name__}"
        )

    # 4. 验证 datasource（如指定，检查 mysql 配置中是否存在）
    datasource = Config.get("file_scanner.datasource", "default")
    if datasource != "default":
        mysql_config = Config.get("mysql", {})
        if isinstance(mysql_config, dict) and datasource not in mysql_config:
            logger.warning(
                f"file_scanner.datasource='{datasource}' 未在 mysql 配置中找到"
            )

    is_valid = len(errors) == 0

    if is_valid:
        logger.info("file_scanner 配置验证通过")
    else:
        for err in errors:
            logger.error(f"file_scanner 配置验证失败: {err}")

    return is_valid, errors


def get_scan_dirs() -> list[str]:
    """
    从配置中获取扫描目录列表，并做基本校验

    自动适配当前平台: Windows 路径在 WSL 下会转换为 /mnt/x/ 格式

    Returns:
        扫描目录路径列表（已适配当前平台）
    """
    from src.core.platform import get_scan_dirs_for_platform

    scan_dirs = Config.get("file_scanner.scan_dirs", [])
    if isinstance(scan_dirs, str):
        scan_dirs = [scan_dirs]
    if not isinstance(scan_dirs, list):
        scan_dirs = []
    return get_scan_dirs_for_platform(scan_dirs)


def get_cron_expression() -> str:
    """
    从配置中获取 cron 表达式

    Returns:
        cron 表达式字符串
    """
    return Config.get("file_scanner.cron", "0 2 * * *")


def is_scheduler_enabled() -> bool:
    """
    从配置中获取定时任务开关

    Returns:
        是否启用定时任务
    """
    return Config.get("file_scanner.enabled", True)
