"""
配置管理组件

提供简洁的配置读取接口，开发者只需调用 Config.get(key, default) 即可获取配置。

功能特性:
- 支持 .yaml/.yml 配置文件读取
- 支持环境变量覆盖
- 提供默认值支持
- 自动初始化，无需手动调用
- 支持平台感知配置: 自动选择 {key}_win 或 {key}_wsl 后缀的配置项

使用示例:
    from src.core.config import Config

    # 带默认值获取
    db_host = Config.get("database.host", "localhost")
    db_port = Config.get("database.port", 3306)

    # 直接获取
    app_name = Config.get("app.name")

    # 平台感知获取: 会自动优先查找 rclone.http_url_win 或 rclone.http_url_wsl
    rclone_url = Config.get("rclone.http_url", "http://127.0.0.1:29314")
"""

from __future__ import annotations

import os
import sys
from typing import Any

import yaml


# ------------------------------------------------------------------------------
# 配置常量
# ------------------------------------------------------------------------------

# 默认配置文件名
DEFAULT_CONFIG_FILE = "config.yaml"

# 配置文件目录名称
CONFIG_DIR_NAME = "config"


# ------------------------------------------------------------------------------
# Config 类
# ------------------------------------------------------------------------------


class Config:
    """
    配置管理类

    提供类方法 Config.get(key, default) 用于读取配置
    配置读取顺序: 环境变量 > 配置文件 > 默认值
    """

    # 类级别的单例和配置数据
    _instance: Config | None = None
    _config_data: dict[str, Any]
    _initialized: bool = False

    def __new__(cls) -> Config:
        """
        单例模式

        确保配置管理器只有一个实例
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        """
        初始化配置解析器

        自动读取配置文件，无需手动调用
        """
        if self._initialized:
            return

        self._config_data = {}
        self._load_config()
        self._initialized = True

    def _get_project_root(self) -> str:
        """
        获取项目根目录

        查找逻辑:
        1. 检查 PROJECT_ROOT 环境变量
        2. PyInstaller 打包模式：可执行文件所在目录
        3. 向上查找 src/ 或 pyproject.toml
        4. 回退到脚本所在目录

        Returns:
            项目根目录路径
        """
        # 优先使用环境变量指定的根目录
        if "PROJECT_ROOT" in os.environ:
            return os.environ["PROJECT_ROOT"]

        # PyInstaller 打包模式：可执行文件所在目录
        if getattr(sys, "frozen", False):
            return os.path.dirname(sys.executable)

        # 尝试向上查找项目根目录
        current = os.path.dirname(os.path.abspath(__file__))

        # 从 src/core/config.py 向上两级到项目根目录
        for _ in range(3):
            parent = os.path.dirname(current)
            if os.path.exists(os.path.join(parent, "pyproject.toml")) or os.path.exists(
                os.path.join(parent, "src")
            ):
                return parent
            current = parent

        # 回退到脚本所在目录
        return os.path.dirname(os.path.abspath(__file__))

    def _get_config_dir(self) -> str:
        """
        获取配置目录路径

        优先使用 CONFIG_DIR 环境变量，否则使用项目根目录下的 config/ 目录

        Returns:
            配置目录的绝对路径
        """
        if "CONFIG_DIR" in os.environ:
            return os.environ["CONFIG_DIR"]

        project_root = self._get_project_root()
        return os.path.join(project_root, CONFIG_DIR_NAME)

    def _load_config(self) -> None:
        """
        加载 YAML 配置文件
        """
        config_dir = self._get_config_dir()

        # 尝试多个可能的配置文件名
        possible_files = ["config.yaml", "config.yml", "config.yaml.example"]

        config_file = None
        for filename in possible_files:
            candidate = os.path.join(config_dir, filename)
            if os.path.exists(candidate):
                config_file = candidate
                break

        if config_file:
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    self._config_data = yaml.safe_load(f) or {}
                print(f"配置已加载: {config_file}")
            except Exception as e:
                print(f"警告: 加载配置文件失败 {config_file}: {e}")
                self._config_data = {}
        else:
            print(f"警告: 未找到配置文件，尝试: {possible_files}")
            self._config_data = {}

    def _get_nested_value(self, data: dict[str, Any], key_parts: list[str]) -> Any | None:
        """
        从嵌套字典中获取值

        Args:
            data: 配置数据字典
            key_parts: 键的各个部分

        Returns:
            配置值，如果未找到返回 None
        """
        current = data
        for part in key_parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current

    def _get_from_config(self, key: str) -> Any | None:
        """
        从配置数据中获取值

        Args:
            key: 配置键名，支持 "section.key" 或 "key" 格式

        Returns:
            配置值，如果未找到返回 None
        """
        if not self._config_data:
            return None

        # 直接作为 section.key 格式查找
        if "." in key:
            parts = key.split(".")
            value = self._get_nested_value(self._config_data, parts)
            if value is not None:
                return value

        # 在顶层键中查找
        if key in self._config_data:
            return self._config_data[key]

        # 遍历所有顶级 section 查找键
        for _section_name, section_data in self._config_data.items():
            if isinstance(section_data, dict) and key in section_data:
                return section_data[key]

        return None

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """
        获取配置值（支持平台感知）

        读取顺序:
        1. 环境变量
        2. 平台特定配置键 (key_win / key_wsl)
        3. 基础配置键 (key)
        4. 默认值

        平台感知说明:
        - Windows 环境: 优先查找 {key}_win
        - WSL 环境: 优先查找 {key}_wsl
        - 其他环境: 直接使用基础键

        例如，获取 rclone.http_url 时:
        - Windows: 优先查找 rclone.http_url_win，没找到再用 rclone.http_url
        - WSL: 优先查找 rclone.http_url_wsl，没找到再用 rclone.http_url

        对于列表类型的配置项（如 file_scanner.scan_dirs），
        平台特定键会完全替换基础键的值，而非合并。

        Args:
            key: 配置键名，支持 "section.key" 或 "key" 格式
            default: 默认值，当配置键不存在时返回此值

        Returns:
            配置值或默认值

        使用示例:
            host = Config.get("database.host", "localhost")
            port = Config.get("database.port", 3306)
            debug = Config.get("app.debug", False)
        """
        # 确保实例已初始化
        if cls._instance is None:
            cls._instance = cls()

        # 1. 优先从环境变量获取
        env_key = key.upper().replace(".", "_")
        if env_key in os.environ:
            value = os.environ[env_key]
            # 尝试转换类型
            return cls._convert_value(value, default)

        # 2. 尝试平台特定配置键
        from src.core.platform import get_platform_suffix

        platform_suffix = get_platform_suffix()
        if platform_suffix:
            platform_key = f"{key}{platform_suffix}"
            instance = cls._instance
            if instance._config_data:
                value = instance._get_from_config(platform_key)
                if value is not None:
                    return (
                        cls._convert_value(str(value), default)
                        if isinstance(value, (int, float, bool))
                        else value
                    )

        # 3. 从配置文件获取基础键
        instance = cls._instance
        if instance._config_data:
            value = instance._get_from_config(key)
            if value is not None:
                return (
                    cls._convert_value(str(value), default)
                    if isinstance(value, (int, float, bool))
                    else value
                )

        # 4. 返回默认值
        return default

    @staticmethod
    def _convert_value(value: str, default: Any) -> Any:
        """
        将字符串值转换为与默认值相同的类型

        Args:
            value: 字符串配置值
            default: 默认值，用于确定目标类型

        Returns:
            转换后的值
        """
        # 如果默认值是布尔值
        if isinstance(default, bool):
            return value.lower() in ("true", "1", "yes", "on")

        # 如果默认值是整数
        if isinstance(default, int):
            try:
                return int(value)
            except (ValueError, TypeError):
                return default

        # 如果默认值是浮点数
        if isinstance(default, float):
            try:
                return float(value)
            except (ValueError, TypeError):
                return default

        # 其他情况返回原始值
        return value

    @classmethod
    def reload(cls) -> None:
        """
        重新加载配置

        重新读取配置文件，适用于配置变更后需要刷新的场景
        """
        if cls._instance is not None:
            cls._instance._config_data = {}
        cls._instance = None
        cls._initialized = False
        # 触发重新初始化
        _ = cls()


# ------------------------------------------------------------------------------
# 模块级别便捷函数
# ------------------------------------------------------------------------------

# 创建全局实例
_config_instance = Config()


def get(key: str, default: Any = None) -> Any:
    """
    获取配置值的便捷函数

    实际调用 Config.get()

    Args:
        key: 配置键名
        default: 默认值

    Returns:
        配置值或默认值
    """
    return Config.get(key, default)
