"""
PikPak云盘操作相关的异常类定义
"""


class PikPakException(Exception):
    """PikPak操作的基础异常类"""
    pass


class InvalidPathError(PikPakException):
    """无效路径异常"""
    pass


class AuthenticationError(PikPakException):
    """认证失败异常"""
    pass


class PermissionError(PikPakException):
    """权限不足异常"""
    pass


class NetworkError(PikPakException):
    """网络连接异常"""
    pass


class ConnectionTimeoutError(PikPakException):
    """连接超时异常"""
    pass


class RetryLimitExceededError(PikPakException):
    """重试次数超限异常"""
    pass


class RCloneError(PikPakException):
    """rclone命令执行异常"""
    pass


class InsufficientSpaceError(PikPakException):
    """存储空间不足异常"""
    pass


class FileNotFoundError(PikPakException):
    """文件未找到异常"""
    pass