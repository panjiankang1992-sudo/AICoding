"""
MySQL Connection Manager

提供 MySQL 连接池管理和连接获取功能
"""

import time
from typing import Dict, Any
from mysql.connector import pooling, Error as MySQLError

from src.core.config import Config
from src.core.logger import logger
from src.services.mysql.exceptions import ConnectionError


class ConnectionManager:
    """
    MySQL 连接管理器

    使用连接池模式管理数据库连接，支持多数据源配置
    """

    _pools: Dict[str, pooling.MySQLConnectionPool] = {}
    _pool_configs: Dict[str, Dict[str, Any]] = {}

    def __init__(self):
        """初始化连接管理器"""
        self._initialized = False

    def _get_pool_config(self, datasource: str = "default") -> Dict[str, Any]:
        """
        获取连接池配置

        Args:
            datasource: 数据源名称

        Returns:
            连接配置字典
        """
        # 优先使用 Config.get 获取配置
        prefix = f"mysql.{datasource}" if datasource != "default" else "database"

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
            logger.info(f"成功创建 MySQL 连接池: {datasource}")
            return pool

        except MySQLError as e:
            logger.error(f"创建 MySQL 连接池失败 [{datasource}]: {str(e)}")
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

    def get_connection(self, datasource: str = "default"):
        """
        从连接池获取连接

        Args:
            datasource: 数据源名称

        Returns:
            MySQL 连接对象
        """
        max_retries = Config.get("mysql.max_retries", 3)
        retry_delay = Config.get("mysql.retry_delay", 1)

        last_exception = None

        for attempt in range(max_retries):
            try:
                pool = self._ensure_pool(datasource)
                connection = pool.get_connection()

                # 验证连接
                connection.ping(reconnect=True)
                logger.debug(
                    f"成功获取 MySQL 连接 [{datasource}], 尝试次数: {attempt + 1}"
                )
                return connection

            except (MySQLError, AttributeError) as e:
                last_exception = e
                logger.warning(
                    f"获取 MySQL 连接失败 [{datasource}], 尝试 {attempt + 1}/{max_retries}: {str(e)}"
                )

                # 清理无效连接池
                if datasource in ConnectionManager._pools:
                    try:
                        del ConnectionManager._pools[datasource]
                    except Exception:
                        pass

                if attempt < max_retries - 1:
                    wait_time = retry_delay * (2**attempt)
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)

        raise ConnectionError(
            f"获取连接失败，重试 {max_retries} 次后仍无法连接: {str(last_exception)}"
        )

    def close_all_pools(self):
        """关闭所有连接池"""
        for datasource, pool in list(ConnectionManager._pools.items()):
            try:
                # 注意: mysql.connector 不提供显式关闭池的方法
                # 连接会在垃圾回收时自动关闭
                logger.info(f"关闭连接池: {datasource}")
            except Exception as e:
                logger.error(f"关闭连接池失败 [{datasource}]: {str(e)}")

        ConnectionManager._pools.clear()
