"""
邮件任务模块

包含异步执行的邮件相关任务
"""
from __future__ import annotations


from src.core.logger import logger
from src.core.config import Config
from src.utils.async_helper import AsyncHelper


class EmailTask:
    """
    邮件任务处理类

    提供异步发送邮件的功能
    """

    def __init__(self):
        """初始化邮件任务"""
        # 从配置中读取邮件相关参数
        self.smtp_host = Config.get("email.smtp_host", "localhost")
        self.smtp_port = Config.get("email.smtp_port", 25)
        self.from_address = Config.get("email.from_address", "noreply@example.com")
        logger.debug("EmailTask 初始化，SMTP: {}:{}", self.smtp_host, self.smtp_port)

    def send_email(self, to: str, subject: str, body: str) -> bool:
        """
        发送邮件

        Args:
            to: 收件人邮箱
            subject: 邮件主题
            body: 邮件正文

        Returns:
            是否发送成功
        """
        logger.info("发送邮件: to={}, subject={}", to, subject)

        # 模拟发送邮件
        # 实际实现应使用 smtplib 发送邮件
        try:
            # 连接 SMTP 服务器
            # 发送邮件
            # 关闭连接
            logger.debug("邮件发送成功: to={}", to)
            return True
        except Exception as e:
            logger.error("邮件发送失败: to={}, error={}", to, str(e))
            return False

    def send_email_async(self, to: str, subject: str, body: str) -> None:
        """
        异步发送邮件

        将发送任务提交到线程池，不等待完成

        Args:
            to: 收件人邮箱
            subject: 邮件主题
            body: 邮件正文
        """
        logger.debug("提交邮件发送任务: to={}", to)
        AsyncHelper.run_async(self.send_email, to, subject, body)

    def send_batch_emails(self, recipients: list[str], subject: str, body: str) -> None:
        """
        批量发送邮件

        为每个收件人异步提交发送任务

        Args:
            recipients: 收件人列表
            subject: 邮件主题
            body: 邮件正文
        """
        logger.info("批量发送邮件: count={}, subject={}", len(recipients), subject)

        for recipient in recipients:
            self.send_email_async(recipient, subject, body)

        logger.debug("批量邮件发送任务已全部提交")


# 全局邮件任务实例
_email_task: EmailTask = None


def get_email_task() -> EmailTask:
    """
    获取邮件任务实例

    Returns:
        EmailTask 实例
    """
    global _email_task
    if _email_task is None:
        _email_task = EmailTask()
    return _email_task


def send_welcome_email(user_email: str, user_name: str) -> None:
    """
    发送欢迎邮件

    Args:
        user_email: 用户邮箱
        user_name: 用户名
    """
    subject = "欢迎注册"
    body = f"""
    亲爱的 {user_name}：

    欢迎加入我们的平台！

    祝您使用愉快。

    此致
    敬礼
    """
    task = get_email_task()
    task.send_email_async(user_email, subject, body)
    logger.debug("欢迎邮件任务已提交: email={}", user_email)


def send_order_notification(order_id: int, user_email: str, order_no: str) -> None:
    """
    发送订单通知邮件

    Args:
        order_id: 订单 ID
        user_email: 用户邮箱
        order_no: 订单号
    """
    subject = f"订单 {order_no} 已确认"
    body = f"""
    您的订单 {order_no} 已确认，正在处理中。

    订单号：{order_no}

    感谢您的购买！
    """
    task = get_email_task()
    task.send_email_async(user_email, subject, body)
    logger.debug("订单通知邮件任务已提交: order_id={}", order_id)
