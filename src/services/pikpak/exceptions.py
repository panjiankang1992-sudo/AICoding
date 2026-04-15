"""
PikPak 异常类定义
"""


class PikPakError(Exception):
    """PikPak 服务基础异常"""

    pass


class InvalidPathError(PikPakError):
    """无效的路径错误"""

    pass


class NetworkError(PikPakError):
    """网络连接错误"""

    pass


class RCloneError(PikPakError):
    """rclone 执行错误"""

    pass


class FileNotFoundError(PikPakError):
    """文件不存在错误"""

    pass
