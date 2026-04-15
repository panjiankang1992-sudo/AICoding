"""
任务模块

包含异步执行的后台任务
"""

from src.tasks.email_tasks import (
    EmailTask,
    get_email_task,
    send_welcome_email,
    send_order_notification,
)

__all__ = [
    "EmailTask",
    "get_email_task",
    "send_welcome_email",
    "send_order_notification",
]
