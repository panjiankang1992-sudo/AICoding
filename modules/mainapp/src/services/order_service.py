"""
订单服务层

包含订单相关的业务逻辑
"""
from __future__ import annotations


from typing import Any

from src.core.logger import logger
from src.core.config import Config


class Order:
    """
    订单实体

    表示系统中的订单对象
    """

    def __init__(self, order_id: int, user_id: int, amount: float, status: str):
        self.order_id = order_id
        self.user_id = user_id
        self.amount = amount
        self.status = status

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.order_id,
            "user_id": self.user_id,
            "amount": self.amount,
            "status": self.status,
        }


class OrderService:
    """
    订单服务

    处理订单相关的业务逻辑
    """

    def __init__(self):
        """初始化订单服务"""
        # 从配置中读取订单过期时间（小时）
        self.expiry_hours = Config.get("order.expiry_hours", 24)
        logger.debug("OrderService 初始化，订单过期时间: {} 小时", self.expiry_hours)

    def get_order(self, order_id: int) -> Order | None:
        """
        根据 ID 获取订单

        Args:
            order_id: 订单 ID

        Returns:
            Order 对象，如果不存在返回 None
        """
        logger.info("获取订单信息: order_id={}", order_id)

        # 模拟从数据库查询
        if order_id <= 0:
            logger.warning("无效的订单 ID: {}", order_id)
            return None

        return Order(order_id, 1, 99.99, "completed")

    def list_orders(self, user_id: int | None = None) -> list[Order]:
        """
        获取订单列表

        Args:
            user_id: 可选的用户 ID，用于筛选该用户的订单

        Returns:
            订单列表
        """
        if user_id:
            logger.info("获取用户 {} 的订单列表", user_id)
        else:
            logger.info("获取所有订单列表")

        # 模拟返回订单列表
        orders = [
            Order(1, 1, 99.99, "completed"),
            Order(2, 1, 199.99, "pending"),
            Order(3, 2, 299.99, "completed"),
        ]

        if user_id:
            orders = [o for o in orders if o.user_id == user_id]

        return orders

    def create_order(self, user_id: int, amount: float, items: list[dict[str, Any]]) -> Order:
        """
        创建新订单

        Args:
            user_id: 用户 ID
            amount: 订单金额
            items: 订单商品列表

        Returns:
            创建的 Order 对象
        """
        logger.info(
            "创建新订单: user_id={}, amount={}, items_count={}",
            user_id,
            amount,
            len(items),
        )

        # 模拟分配订单 ID
        order_id = 100

        # 异步发送订单通知
        self._send_order_notification(order_id, user_id)

        return Order(order_id, user_id, amount, "pending")

    def _send_order_notification(self, order_id: int, user_id: int) -> None:
        """
        发送订单通知（异步）

        Args:
            order_id: 订单 ID
            user_id: 用户 ID
        """
        from src.utils.async_helper import AsyncHelper

        def do_notify():
            logger.info("发送订单通知: order_id={}, user_id={}", order_id, user_id)
            # 实际发送通知逻辑
            pass

        # 异步执行，不等待完成
        AsyncHelper.run_async(do_notify)
        logger.debug("订单通知任务已提交: order_id={}", order_id)

    def cancel_order(self, order_id: int) -> bool:
        """
        取消订单

        Args:
            order_id: 订单 ID

        Returns:
            是否取消成功
        """
        logger.warning("取消订单: order_id={}", order_id)

        # 检查订单状态
        order = self.get_order(order_id)
        if order and order.status == "completed":
            logger.error("无法取消已完成的订单: order_id={}", order_id)
            return False

        return True

    def complete_order(self, order_id: int) -> bool:
        """
        完成订单

        Args:
            order_id: 订单 ID

        Returns:
            是否完成成功
        """
        logger.info("完成订单: order_id={}", order_id)
        return True
