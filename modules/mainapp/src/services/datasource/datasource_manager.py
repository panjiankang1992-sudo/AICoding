"""
数据源管理模块

提供数据源配置的加载、解密、查询和管理功能。
优先从数据库 datasource_config 表读取，回退到 JSON 文件。
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, asdict
from typing import Any

from src.core.config import Config
from src.core.logger import logger
from src.services.encryption.encryption_service import EncryptionService


# 环境类型映射：支持中英文
ENV_MAP = {
    # 中文
    "开发": "dev",
    "测试": "test",
    "现网": "prod",
    # 英文
    "dev": "dev",
    "test": "test",
    "prod": "prod",
}


@dataclass
class DataSourceConfig:
    """数据源配置实体"""

    name: str
    environment: str  # dev, test, prod
    type: str  # mysql, 未来可扩展
    host: str
    port: int = 3306
    user: str = "root"
    password: str = ""  # 加密后的密文
    database: str = ""
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        """转换为字典（包含密码）"""
        return asdict(self)

    def to_dict_safe(self) -> dict[str, Any]:
        """转换为字典（不包含密码，用于返回给API）"""
        d = asdict(self)
        d.pop("password", None)
        return d

    def to_connection_dict(self, decrypted_password: str) -> dict[str, Any]:
        """
        转换为连接配置字典（包含解密后的密码）

        Args:
            decrypted_password: 解密后的明文密码

        Returns:
            适合 ConnectionManager 使用的连接配置字典
        """
        return {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": decrypted_password,
            "database": self.database,
        }

    def to_db_row(self) -> dict[str, Any]:
        """转换为数据库行格式"""
        return {
            "name": self.name,
            "environment": self.environment,
            "type": self.type,
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": self.database,
            "description": self.description,
        }

    @classmethod
    def from_db_row(cls, row: dict[str, Any]) -> DataSourceConfig:
        """从数据库行创建配置对象"""
        return cls(
            name=row["name"],
            environment=row.get("environment", "dev"),
            type=row.get("type", "mysql"),
            host=row.get("host", "localhost"),
            port=row.get("port", 3306),
            user=row.get("user", "root"),
            password=row.get("password", ""),
            database=row.get("database", ""),
            description=row.get("description", ""),
        )


class DataSourceManager:
    """
    数据源管理器

    优先从数据库 datasource_config 表加载数据源配置，
    如果数据库不可用则回退到 config/datasource_list.json。
    添加新数据源时同时写入数据库和 JSON 文件（双写）。
    """

    _instance = None
    _datasources: dict[str, DataSourceConfig] = {}
    _initialized: bool = False
    _encryption_service: EncryptionService | None = None
    _mysql_ops: Any = None  # MySQLOperations 实例，懒加载

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """初始化数据源管理器，加载配置"""
        # 防止递归：在深入初始化之前先标记，避免 DataSourceManager → MySQLOperations → ConnectionManager → DataSourceManager 死循环
        if self._initialized:
            return

        # 立即标记为已初始化，防止递归调用时重复初始化
        self._initialized = True
        self._datasources = {}
        self._encryption_service = EncryptionService()
        self._load_datasources()

    def _get_mysql_ops(self) -> Any:
        """懒加载 MySQLOperations 实例（避免循环导入）"""
        if self._mysql_ops is None:
            from src.services.mysql.mysql_operations import MySQLOperations
            self._mysql_ops = MySQLOperations()
        return self._mysql_ops

    def _load_from_database(self) -> bool:
        """
        从数据库加载所有数据源配置

        Returns:
            是否成功从数据库加载
        """
        try:
            mysql_ops = self._get_mysql_ops()
            result = mysql_ops.execute_query(
                "SELECT * FROM datasource_config ORDER BY id"
            )

            if not result.get("success"):
                logger.warning("从数据库查询数据源失败: %s", result.get("error", "未知"))
                return False

            rows = result.get("data", {}).get("rows", [])
            loaded_count = 0
            for row in rows:
                try:
                    config = DataSourceConfig.from_db_row(row)
                    self._datasources[config.name] = config
                    loaded_count += 1
                except Exception as e:
                    logger.error("加载数据源配置失败: %s，跳过", str(e))

            logger.info("从数据库成功加载 %d 个数据源配置", loaded_count)
            return True

        except Exception as e:
            logger.warning("从数据库加载数据源失败: %s，将使用 JSON 回退", str(e))
            return False

    def _get_config_path(self) -> str:
        """获取数据源配置文件路径"""
        # 优先使用环境变量指定的根目录（打包后由 __main__.py 设置）
        if "PROJECT_ROOT" in os.environ:
            return os.path.join(
                os.environ["PROJECT_ROOT"], "config", "datasource_list.json"
            )

        # PyInstaller 打包模式：可执行文件所在目录
        if getattr(sys, "frozen", False):
            app_root = os.path.dirname(sys.executable)
            return os.path.join(app_root, "config", "datasource_list.json")

        # 开发模式：向上查找 src/ 或 pyproject.toml
        current = os.path.dirname(os.path.abspath(__file__))
        for _ in range(4):
            parent = os.path.dirname(current)
            if os.path.exists(os.path.join(parent, "pyproject.toml")) or os.path.exists(
                os.path.join(parent, "src")
            ):
                return os.path.join(parent, "config", "datasource_list.json")
            current = parent

        # 回退：基于 __file__ 向上4级（datasource_manager.py → datasource → services → src → project_root）
        project_root = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        )
        return os.path.join(project_root, "config", "datasource_list.json")

    def _load_from_json(self) -> None:
        """从 datasource_list.json 加载数据源配置（回退方式）"""
        config_path = self._get_config_path()

        if not os.path.exists(config_path):
            logger.info(
                "数据源配置文件不存在: %s，将使用 config.yaml 回退模式",
                config_path,
            )
            return

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                datasource_list = json.load(f)

            if not isinstance(datasource_list, list):
                logger.error(
                    "数据源配置文件格式错误: 期望列表，得到 %s",
                    type(datasource_list).__name__,
                )
                return

            seen_names = set()
            for item in datasource_list:
                try:
                    name = item.get("name", "")
                    if name in seen_names:
                        logger.warning(
                            "数据源名称重复: %s，将使用第一个出现的配置", name
                        )
                        continue
                    seen_names.add(name)

                    config = DataSourceConfig(
                        name=name,
                        environment=item.get("environment", "dev"),
                        type=item.get("type", "mysql"),
                        host=item.get("host", "localhost"),
                        port=item.get("port", 3306),
                        user=item.get("user", "root"),
                        password=item.get("password", ""),
                        database=item.get("database", ""),
                        description=item.get("description", ""),
                    )
                    self._datasources[name] = config
                except Exception as e:
                    logger.error("加载数据源配置失败: %s，跳过此项", str(e))

            logger.info("从 JSON 文件成功加载 %d 个数据源配置", len(self._datasources))

        except json.JSONDecodeError as e:
            logger.error("数据源配置文件 JSON 解析失败: %s", str(e))
        except Exception as e:
            logger.error("加载数据源配置文件失败: %s", str(e))

    def _load_datasources(self) -> None:
        """
        加载数据源配置

        优先从数据库 datasource_config 表加载，
        如果数据库不可用则回退到 JSON 文件。
        """
        # 直接从数据库加载，不执行 DDL（表需手动创建）
        if self._load_from_database():
            return

        # 数据库不可用，从 JSON 文件加载
        logger.info("数据库不可用，从 JSON 文件加载数据源配置")
        self._load_from_json()

    def _decrypt_password(self, encrypted_password: str) -> str:
        """
        解密密码

        Args:
            encrypted_password: 加密后的密文密码

        Returns:
            解密后的明文密码，如果解密失败则返回原始密码（兼容明文）
        """
        if not encrypted_password:
            return ""

        # 尝试检测是否为 Fernet 密文（以 gAAAAAB 开头）
        if encrypted_password.startswith("gAAAAAB"):
            try:
                return self._encryption_service.decrypt(encrypted_password)
            except Exception as e:
                logger.warning("密码解密失败: %s，将使用原始值作为明文密码", str(e))
                return encrypted_password

        # 非密文格式，直接当作明文返回（兼容未迁移的场景）
        return encrypted_password

    def get_datasource(self, name: str) -> dict[str, Any] | None:
        """
        获取指定数据源的完整配置（包含解密后的密码）

        Args:
            name: 数据源名称

        Returns:
            包含解密后密码的连接配置字典，未找到返回 None
        """
        config = self._datasources.get(name)
        if config is None:
            return None

        # 解密密码
        decrypted_password = self._decrypt_password(config.password)

        result = config.to_dict()
        result["password"] = decrypted_password
        result["_decrypted"] = True
        return result

    def get_datasource_config(self, name: str) -> DataSourceConfig | None:
        """
        获取指定数据源的原始配置对象

        Args:
            name: 数据源名称

        Returns:
            DataSourceConfig 对象，未找到返回 None
        """
        return self._datasources.get(name)

    def get_connection_config(self, name: str = "default") -> dict[str, Any] | None:
        """
        获取适合 ConnectionManager 使用的连接配置

        Args:
            name: 数据源名称，默认 "default"

        Returns:
            包含 host, port, user, password, database 的连接配置字典
        """
        config = self._datasources.get(name)
        if config is None:
            return None

        decrypted_password = self._decrypt_password(config.password)
        return config.to_connection_dict(decrypted_password)

    def list_datasources(self, environment: str = "") -> list[str]:
        """
        获取数据源名称列表

        Args:
            environment: 环境类型筛选（dev/test/prod 或中文 开发/测试/现网），
                        为空时返回所有数据源

        Returns:
            数据源名称列表
        """
        # 标准化环境参数
        normalized_env = ENV_MAP.get(environment, environment) if environment else ""

        if not normalized_env:
            # 不筛选，返回所有数据源名称
            return list(self._datasources.keys())

        # 按标准化的环境类型筛选
        result = []
        for name, config in self._datasources.items():
            # 标准化配置中的环境值
            config_env = ENV_MAP.get(config.environment, config.environment)
            if config_env == normalized_env:
                result.append(name)

        return result

    def get_datasource_safe(self, name: str) -> dict[str, Any] | None:
        """
        获取指定数据源的详细信息（不含密码）

        Args:
            name: 数据源名称

        Returns:
            不包含密码的数据源信息字典，未找到返回 None
        """
        config = self._datasources.get(name)
        if config is None:
            return None

        return config.to_dict_safe()

    def add_datasource(
        self,
        name: str,
        environment: str = "dev",
        type: str = "mysql",
        host: str = "localhost",
        port: int = 3306,
        user: str = "root",
        password: str = "",
        database: str = "",
        description: str = "",
    ) -> dict[str, Any]:
        """
        添加新数据源

        同时写入数据库和 JSON 文件（双写），确保数据一致性。

        Args:
            name: 数据源名称（唯一标识）
            environment: 环境类型 (dev/test/prod 或中文 开发/测试/现网)
            type: 数据源类型，默认 mysql
            host: 主机地址
            port: 端口号，默认 3306
            user: 用户名，默认 root
            password: 密码（明文，系统会自动加密存储）
            database: 数据库名
            description: 数据源描述

        Returns:
            操作结果字典

        Raises:
            ValueError: 数据源名称已存在或参数无效
        """
        # 参数校验
        if not name or not name.strip():
            raise ValueError("数据源名称不能为空")

        name = name.strip()

        # 检查名称唯一性
        if name in self._datasources:
            raise ValueError(f"数据源名称已存在: {name}")

        # 标准化环境类型
        normalized_env = ENV_MAP.get(environment, environment)

        # 加密密码（如果提供的是明文而非 Fernet 密文）
        stored_password = password
        if password and not password.startswith("gAAAAAB"):
            stored_password = self._encryption_service.encrypt(password)
            logger.info("数据源 '%s' 密码已加密存储", name)

        # 创建配置对象
        config = DataSourceConfig(
            name=name,
            environment=normalized_env,
            type=type,
            host=host,
            port=port,
            user=user,
            password=stored_password,
            database=database,
            description=description,
        )

        # 添加到内存
        self._datasources[name] = config

        # 写入数据库（主要存储）
        db_success = self._save_to_database(config)

        # 写入 JSON 文件（备份/回退）
        self._save_datasources()

        if db_success:
            logger.info(
                "添加数据源成功: name=%s, host=%s:%d, database=%s",
                name, host, port, database,
            )
        else:
            logger.warning(
                "数据源已添加到内存和 JSON，但数据库写入失败: name=%s",
                name,
            )

        return {"success": True, "data": config.to_dict_safe()}

    def _save_to_database(self, config: DataSourceConfig) -> bool:
        """
        将单个数据源保存到数据库

        Args:
            config: 数据源配置对象

        Returns:
            是否保存成功
        """
        try:
            mysql_ops = self._get_mysql_ops()
            row = config.to_db_row()

            # 使用 INSERT ... ON DUPLICATE KEY UPDATE 实现幂等写入
            sql = """
            INSERT INTO datasource_config
                (name, environment, type, host, port, user, password, database, description)
            VALUES
                (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                environment = VALUES(environment),
                type = VALUES(type),
                host = VALUES(host),
                port = VALUES(port),
                user = VALUES(user),
                password = VALUES(password),
                database = VALUES(database),
                description = VALUES(description)
            """
            params = (
                row["name"],
                row["environment"],
                row["type"],
                row["host"],
                row["port"],
                row["user"],
                row["password"],
                row["database"],
                row["description"],
            )

            result = mysql_ops.execute_dml_safe(sql, params)
            if result.get("success"):
                logger.info("数据源 '%s' 已保存到数据库", config.name)
                return True
            else:
                logger.warning("数据源 '%s' 数据库写入失败: %s", config.name, result.get("error"))
                return False

        except Exception as e:
            logger.warning("数据源 '%s' 数据库写入失败: %s", config.name, str(e))
            return False

    def _save_datasources(self) -> None:
        """将当前数据源配置保存到 datasource_list.json（备份）"""
        config_path = self._get_config_path()

        # 确保配置目录存在
        config_dir = os.path.dirname(config_path)
        os.makedirs(config_dir, exist_ok=True)

        # 转换为列表格式
        datasource_list = []
        for config in self._datasources.values():
            datasource_list.append(asdict(config))

        try:
            with open(config_path, "w", encoding="utf-8") as f:
                json.dump(datasource_list, f, indent=2, ensure_ascii=False)
            logger.info("数据源配置已保存到 JSON: %s", config_path)
        except Exception as e:
            logger.error("保存数据源配置到 JSON 失败: %s", str(e))
            # JSON 写入失败不影响主流程，数据库是主要存储

    def migrate_json_to_database(self) -> dict[str, Any]:
        """
        将 JSON 配置文件中的数据源迁移到数据库

        Returns:
            迁移结果统计
        """
        # 确保表存在
        if not self._ensure_table_exists():
            return {"success": False, "error": "无法创建 datasource_config 表"}

        migrated = 0
        skipped = 0
        errors = 0

        for name, config in self._datasources.items():
            if self._save_to_database(config):
                migrated += 1
            else:
                errors += 1

        logger.info(
            "JSON → 数据库迁移完成: 迁移 %d 个, 错误 %d 个",
            migrated, errors,
        )

        return {
            "success": errors == 0,
            "migrated": migrated,
            "skipped": skipped,
            "errors": errors,
        }

    @classmethod
    def reset(cls):
        """重置单例实例（用于配置变更后重新初始化）"""
        cls._datasources = {}
        cls._initialized = False
        cls._instance = None