"""
依赖注入模块

定义 API 层使用的依赖，如数据库连接、会话管理等
"""
from __future__ import annotations

from typing import Any, Generator
from src.core.logger import logger


class Database:
    """
    数据库连接模拟类

    实际项目中应替换为真实的数据库连接池
    """

    def __init__(self):
        """初始化数据库连接"""
        self.connected = False
        logger.debug("数据库对象已创建")

    def connect(self) -> None:
        """建立数据库连接"""
        if not self.connected:
            logger.info("建立数据库连接")
            self.connected = True

    def disconnect(self) -> None:
        """关闭数据库连接"""
        if self.connected:
            logger.info("关闭数据库连接")
            self.connected = False

    def query(self, sql: str) -> list[dict[str, Any]]:
        """
        执行查询

        Args:
            sql: SQL 查询语句

        Returns:
            查询结果列表
        """
        logger.debug("执行查询: {}", sql)
        return []


# 全局数据库实例
_db_instance: Database | None = None


def get_db() -> Generator[Database, None, None]:
    """
    获取数据库连接的依赖注入函数

    使用生成器模式确保连接正确关闭

    Yields:
        Database 实例

    使用示例:
        @app.route("/users")
        def get_users(db = Depends(get_db)):
            return db.query("SELECT * FROM users")
    """
    global _db_instance

    if _db_instance is None:
        _db_instance = Database()

    _db_instance.connect()
    try:
        yield _db_instance
    finally:
        pass  # 连接池模式，不需要每次都断开


def close_db() -> None:
    """
    关闭数据库连接

    应用退出时调用
    """
    global _db_instance
    if _db_instance is not None:
        _db_instance.disconnect()
        _db_instance = None
