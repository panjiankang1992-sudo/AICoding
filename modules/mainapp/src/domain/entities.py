"""
领域实体模块

定义领域层的实体对象
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime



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
    phone: str | None = None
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
    remark: str | None = None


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


@dataclass
class FileRecordEntity:
    """
    文件记录实体

    表示扫描发现的文件元数据记录
    """

    id: int | None = None
    file_name: str = ""
    file_path: str = ""
    file_size: int = 0
    md5: str = ""
    tags: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class ErrorDetail:
    """
    错误详情

    扫描过程中记录的单个错误信息
    """

    file_path: str = ""
    error_message: str = ""


@dataclass
class ScanResult:
    """
    扫描结果

    扫描任务的返回结果，包含各项统计指标
    """

    total_scanned: int = 0
    new_records: int = 0
    updated_records: int = 0
    skipped_unchanged: int = 0
    errors: int = 0
    error_details: list[ErrorDetail] = field(default_factory=list)
    status: str = "completed"  # completed, running, skipped
    message: str = ""
    # DEPRECATED: deleted_duplicates 已废弃，删除逻辑已移除
    # 保留此字段仅用于保持向后兼容
    deleted_duplicates: int = 0
