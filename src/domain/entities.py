"""
领域实体模块

定义领域层的实体对象
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class BaseEntity:
    """
    基础实体类

    所有领域实体的基类，提供公共字段
    """

    id: int
    created_at: datetime
    updated_at: datetime


@dataclass
class UserEntity(BaseEntity):
    """
    用户实体

    表示系统中的用户
    """

    name: str
    email: str
    phone: Optional[str] = None
    status: str = "active"  # active, inactive, banned


@dataclass
class OrderEntity(BaseEntity):
    """
    订单实体

    表示系统中的订单
    """

    user_id: int
    order_no: str
    amount: float
    status: str = "pending"  # pending, paid, shipped, completed, cancelled
    remark: Optional[str] = None


@dataclass
class ProductEntity(BaseEntity):
    """
    商品实体

    表示系统中的商品
    """

    name: str
    description: str
    price: float
    stock: int
    category: str = "default"
