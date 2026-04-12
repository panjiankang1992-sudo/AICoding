import json
from pathlib import Path

# 配置文件路径（自动找同级目录的 config.json）
CONFIG_FILE = Path(__file__).parent / "config.json"

class Config:
    _config = None

    @staticmethod
    def _load():
        """只加载一次配置"""
        if Config._config is not None:
            return

        # 找不到配置文件直接退出
        if not CONFIG_FILE.exists():
            raise SystemExit(f"❌ 配置文件不存在：{CONFIG_FILE}")

        # 读取配置
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                Config._config = json.load(f)
        except Exception as e:
            raise SystemExit(f"❌ 配置文件加载失败：{str(e)}")

    @staticmethod
    def get_common(key: str, default=None):
        """获取 common 配置，支持默认值"""
        Config._load()
        return Config._config["common"].get(key, default)

    @staticmethod
    def get_pikpak(key: str, default=None):
        """获取 pikpak 配置，支持默认值"""
        Config._load()
        return Config._config["pikpak"].get(key, default)