"""
领域事件模块

定义领域层的事件对象
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class BaseEvent:
    """
    基础事件类

    所有领域事件的基类
    """

    event_id: str
    occurred_at: datetime
    event_type: str


@dataclass
class UserCreatedEvent(BaseEvent):
    """
    用户创建事件

    当新用户创建时触发
    """

    user_id: int
    user_name: str
    user_email: str

    def __post_init__(self):
        self.event_type = "user.created"


@dataclass
class OrderCreatedEvent(BaseEvent):
    """
    订单创建事件

    当新订单创建时触发
    """

    order_id: int
    user_id: int
    amount: float
    items_count: int

    def __post_init__(self):
        self.event_type = "order.created"


@dataclass
class OrderPaidEvent(BaseEvent):
    """
    订单支付事件

    当订单支付成功时触发
    """

    order_id: int
    user_id: int
    amount: float
    payment_method: str

    def __post_init__(self):
        self.event_type = "order.paid"


@dataclass
class EventHandler:
    """
    事件处理器

    处理领域事件的类
    """

    @staticmethod
    def handle_user_created(event: UserCreatedEvent) -> None:
        """
        处理用户创建事件

        Args:
            event: 用户创建事件
        """
        from src.core.logger import logger

        logger.info(
            "处理用户创建事件: user_id={}, email={}", event.user_id, event.user_email
        )

        # 发送欢迎邮件等后续操作
        # ...

    @staticmethod
    def handle_order_created(event: OrderCreatedEvent) -> None:
        """
        处理订单创建事件

        Args:
            event: 订单创建事件
        """
        from src.core.logger import logger

        logger.info(
            "处理订单创建事件: order_id={}, amount={}", event.order_id, event.amount
        )

        # 发送订单确认邮件等后续操作
        # ...

    @staticmethod
    def handle_order_paid(event: OrderPaidEvent) -> None:
        """
        处理订单支付事件

        Args:
            event: 订单支付事件
        """
        from src.core.logger import logger

        logger.info(
            "处理订单支付事件: order_id={}, payment={}",
            event.order_id,
            event.payment_method,
        )

        # 触发库存扣减、物流通知等后续操作
        # ...
