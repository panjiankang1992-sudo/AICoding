"""
领域层模块

包含实体和事件定义
"""

from src.domain.entities import BaseEntity, UserEntity, OrderEntity, ProductEntity
from src.domain.events import (
    BaseEvent,
    UserCreatedEvent,
    OrderCreatedEvent,
    OrderPaidEvent,
    EventHandler,
)

__all__ = [
    "BaseEntity",
    "UserEntity",
    "OrderEntity",
    "ProductEntity",
    "BaseEvent",
    "UserCreatedEvent",
    "OrderCreatedEvent",
    "OrderPaidEvent",
    "EventHandler",
]
