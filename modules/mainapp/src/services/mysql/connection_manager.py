from __future__ import annotations

"""
MySQL Connection Manager

提供 MySQL 连接池管理和连接获取功能
支持从 datasource_list.json 或 config.yaml 读取配置
"""

import time
from typing import Any

from mysql.connector import pooling, Error as MySQLError

from src.core.config import Config
from src.core.logger import logger
from src.services.mysql.exceptions import ConnectionError
from src.services.datasource.datasource_manager import DataSourceManager
from src.services.encryption.encryption_service import EncryptionService


class ConnectionManager:
    """
    MySQL 连接管理器

    使用连接池模式管理数据库连接，支持多数据源配置。
    优先从 datasource_list.json 读取配置，回退到 config.yaml。
    """

    _pools: dict[str, pooling.MySQLConnectionPool] = {}
    _pool_configs: dict[str, dict[str, Any]] = {}
    _datasource_manager: DataSourceManager | None = None
    _encryption_service: EncryptionService | None = None

    def __init__(self) -> None:
        """初始化连接管理器"""
        self._initialized = False

    def _init_services(self) -> None:
        """懒加载初始化数据源管理器和加密服务"""
        if ConnectionManager._datasource_manager is None:
            try:
                ConnectionManager._datasource_manager = DataSourceManager()
            except RecursionError:
                logger.warning("DataSourceManager 递归初始化，跳过（将使用 config.yaml 回退模式）")
                ConnectionManager._datasource_manager = None
            except Exception as e:
                logger.warning(
                    "数据源管理器初始化失败: %s，将使用 config.yaml 回退模式",
                    str(e),
                )
                ConnectionManager._datasource_manager = None

        if ConnectionManager._encryption_service is None:
            try:
                ConnectionManager._encryption_service = EncryptionService()
            except Exception:
                ConnectionManager._encryption_service = None

    def _get_pool_config(self, datasource: str = "default") -> dict[str, Any]:
        """
        获取连接池配置

        优先从 datasource_list.json 读取，回退到 config.yaml。
        如果密码看起来是 Fernet 密文，自动解密。

        Args:
            datasource: 数据源名称

        Returns:
            连接配置字典
        """
        self._init_services()

        # 优先从 DataSourceManager 获取配置
        if ConnectionManager._datasource_manager is not None:
            ds_config = ConnectionManager._datasource_manager.get_connection_config(
                datasource
            )
            if ds_config is not None:
                # 从 datasource_list.json 获取到的配置，密码已经解密
                config: dict[str, Any] = {
                    "host": ds_config.get("host", "localhost"),
                    "port": ds_config.get("port", 3306),
                    "database": ds_config.get("database", ""),
                    "user": ds_config.get("user", "root"),
                    "password": ds_config.get("password", ""),
                    "pool_name": f"pool_{datasource}",
                    "pool_size": 5,
                    "pool_reset_session": True,
                    "autocommit": False,
                }
                logger.debug("从 datasource_list.json 获取数据源配置: %s", datasource)
                return config

        # 回退到 config.yaml 读取
        prefix = f"mysql.{datasource}"
        config = {
            "host": Config.get(f"{prefix}.host", "localhost"),
            "port": Config.get(f"{prefix}.port", 3306),
            "database": Config.get(f"{prefix}.database", ""),
            "user": Config.get(f"{prefix}.user", "root"),
            "password": Config.get(f"{prefix}.password", ""),
            "pool_name": f"pool_{datasource}",
            "pool_size": Config.get(f"{prefix}.pool_size", 5),
            "pool_reset_session": True,
            "autocommit": False,
        }

        # 如果密码看起来是 Fernet 密文，尝试解密
        password: str = config["password"]
        if password and isinstance(password, str) and password.startswith("gAAAAAB"):
            if (
                ConnectionManager._encryption_service is not None
                and ConnectionManager._encryption_service.is_configured()
            ):
                try:
                    config["password"] = ConnectionManager._encryption_service.decrypt(
                        password
                    )
                    logger.debug("从 config.yaml 解密密码成功: %s", datasource)
                except Exception as e:
                    logger.warning(
                        "从 config.yaml 解密密码失败: %s，将使用原始密码", str(e)
                    )

        logger.debug("从 config.yaml 获取数据源配置: %s", datasource)
        return config

    def _create_pool(self, datasource: str = "default") -> pooling.MySQLConnectionPool:
        """
        创建连接池

        Args:
            datasource: 数据源名称

        Returns:
            MySQL 连接池实例
        """
        try:
            config = self._get_pool_config(datasource)

            pool_config = {
                "pool_name": config["pool_name"],
                "pool_size": config["pool_size"],
                "pool_reset_session": config["pool_reset_session"],
                "host": config["host"],
                "port": config["port"],
                "database": config["database"],
                "user": config["user"],
                "password": config["password"],
                "autocommit": config["autocommit"],
            }

            pool = pooling.MySQLConnectionPool(**pool_config)
            logger.info("成功创建 MySQL 连接池: %s", datasource)
            return pool

        except MySQLError as e:
            logger.error("创建 MySQL 连接池失败 [%s]: %s", datasource, str(e))
            raise ConnectionError(f"创建连接池失败: {str(e)}")

    def _ensure_pool(self, datasource: str = "default") -> pooling.MySQLConnectionPool:
        """
        确保连接池已创建

        Args:
            datasource: 数据源名称

        Returns:
            MySQL 连接池实例
        """
        if datasource not in ConnectionManager._pools:
            ConnectionManager._pools[datasource] = self._create_pool(datasource)
        return ConnectionManager._pools[datasource]

    def get_connection(self, datasource: str = "default") -> Any:
        """
        从连接池获取连接

        Args:
            datasource: 数据源名称

        Returns:
            MySQL 连接对象
        """
        max_retries: int = Config.get("mysql.max_retries", 3)
        retry_delay: int = Config.get("mysql.retry_delay", 1)

        last_exception: Exception | None = None

        for attempt in range(max_retries):
            try:
                pool = self._ensure_pool(datasource)
                connection = pool.get_connection()

                # 验证连接
                connection.ping(reconnect=True)
                logger.debug(
                    "成功获取 MySQL 连接 [%s], 尝试次数: %d",
                    datasource,
                    attempt + 1,
                )
                return connection

            except (MySQLError, AttributeError) as e:
                last_exception = e
                logger.warning(
                    "获取 MySQL 连接失败 [%s], 尝试 %d/%d: %s",
                    datasource,
                    attempt + 1,
                    max_retries,
                    str(e),
                )

                # 清理无效连接池
                if datasource in ConnectionManager._pools:
                    try:
                        del ConnectionManager._pools[datasource]
                    except Exception:
                        pass

                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2**attempt)
                    logger.info("等待 %d 秒后重试...", wait_time)
                    time.sleep(wait_time)

        raise ConnectionError(
            f"获取连接失败，重试 {max_retries} 次后仍无法连接: {str(last_exception)}"
        )

    def close_all_pools(self) -> None:
        """关闭所有连接池"""
        for datasource, pool in list(ConnectionManager._pools.items()):
            try:
                # 注意: mysql.connector 不提供显式关闭池的方法
                # 连接会在垃圾回收时自动关闭
                logger.info("关闭连接池: %s", datasource)
            except Exception as e:
                logger.error("关闭连接池失败 [%s]: %s", datasource, str(e))

        ConnectionManager._pools.clear()