"""
用户服务层

包含用户相关的业务逻辑
"""

from typing import Optional, List
from src.core.logger import logger
from src.core.config import Config


class User:
    """
    用户实体

    表示系统中的用户对象
    """

    def __init__(self, user_id: int, name: str, email: str):
        self.user_id = user_id
        self.name = name
        self.email = email

    def to_dict(self) -> dict:
        """转换为字典"""
        return {"id": self.user_id, "name": self.name, "email": self.email}


class UserService:
    """
    用户服务

    处理用户相关的业务逻辑
    """

    def __init__(self):
        """初始化用户服务"""
        # 从配置中读取默认分页大小
        self.page_size = Config.get("user.page_size", 20)
        logger.debug("UserService 初始化，分页大小: {}", self.page_size)

    def get_user(self, user_id: int) -> Optional[User]:
        """
        根据 ID 获取用户

        Args:
            user_id: 用户 ID

        Returns:
            User 对象，如果不存在返回 None
        """
        logger.info("获取用户信息: user_id={}", user_id)

        # 模拟从数据库查询
        if user_id <= 0:
            logger.warning("无效的用户 ID: {}", user_id)
            return None

        # 返回模拟用户
        return User(user_id, "张三", "zhangsan@example.com")

    def list_users(self, page: int = 1, page_size: Optional[int] = None) -> List[User]:
        """
        获取用户列表（分页）

        Args:
            page: 页码，从 1 开始
            page_size: 每页数量，默认使用配置中的值

        Returns:
            用户列表
        """
        size = page_size or self.page_size
        logger.info("获取用户列表: page={}, page_size={}", page, size)

        # 模拟返回用户列表
        users = []
        for i in range(size):
            user_id = (page - 1) * size + i + 1
            users.append(User(user_id, f"用户{i + 1}", f"user{i + 1}@example.com"))

        return users

    def create_user(self, name: str, email: str) -> User:
        """
        创建新用户

        Args:
            name: 用户名
            email: 邮箱

        Returns:
            创建的 User 对象
        """
        logger.info("创建新用户: name={}, email={}", name, email)

        # 模拟分配用户 ID
        user_id = 100

        # 发送欢迎邮件（异步）
        self._send_welcome_email(user_id, email)

        return User(user_id, name, email)

    def _send_welcome_email(self, user_id: int, email: str) -> None:
        """
        发送欢迎邮件（异步）

        Args:
            user_id: 用户 ID
            email: 邮箱地址
        """
        from src.utils.async_helper import AsyncHelper

        def do_send():
            logger.info("发送欢迎邮件: user_id={}, email={}", user_id, email)
            # 实际发送邮件逻辑
            pass

        # 异步执行，不等待完成
        AsyncHelper.run_async(do_send)
        logger.debug("欢迎邮件任务已提交: user_id={}", user_id)

    def update_user(self, user_id: int, name: str = None, email: str = None) -> bool:
        """
        更新用户信息

        Args:
            user_id: 用户 ID
            name: 新用户名（可选）
            email: 新邮箱（可选）

        Returns:
            是否更新成功
        """
        logger.info("更新用户信息: user_id={}, name={}, email={}", user_id, name, email)

        if name:
            logger.debug("更新用户名: user_id={}, new_name={}", user_id, name)
        if email:
            logger.debug("更新邮箱: user_id={}, new_email={}", user_id, email)

        return True

    def delete_user(self, user_id: int) -> bool:
        """
        删除用户

        Args:
            user_id: 用户 ID

        Returns:
            是否删除成功
        """
        logger.warning("删除用户: user_id={}", user_id)
        return True
