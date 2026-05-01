from __future__ import annotations

"""MySQL 异常类定义"""


class MySQLError(Exception):
    """MySQL 服务基础异常"""

    pass


class QueryError(MySQLError):
    """SQL 查询执行错误"""

    pass


class ConnectionError(MySQLError):
    """数据库连接错误"""

    pass


class ValidationError(MySQLError):
    """参数验证错误"""

    pass


class IntegrityError(MySQLError):
    """数据完整性错误（如外键约束、唯一约束等）"""

    pass