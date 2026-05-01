"""
安全模块

提供安全相关的工具函数
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from src.core.logger import logger
from src.core.config import Config


class Security:
    """
    安全工具类

    提供密码哈希、token 生成等安全相关功能
    """

    @staticmethod
    def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
        """
        密码哈希

        使用 SHA-256 生成密码哈希值

        Args:
            password: 明文密码
            salt: 盐值，默认自动生成

        Returns:
            (哈希值, 盐值) 元组
        """
        if salt is None:
            salt = secrets.token_hex(16)

        # 使用 PBKDF2 或 Argon2，实际项目建议使用 argon2-cffi
        hash_obj = hashlib.sha256((password + salt).encode())
        hashed = hash_obj.hexdigest()

        logger.debug("密码已哈希")
        return hashed, salt

    @staticmethod
    def verify_password(password: str, hashed: str, salt: str) -> bool:
        """
        验证密码

        Args:
            password: 明文密码
            hashed: 哈希值
            salt: 盐值

        Returns:
            是否验证通过
        """
        hash_obj = hashlib.sha256((password + salt).encode())
        computed = hash_obj.hexdigest()

        result = hmac.compare_digest(computed, hashed)
        if not result:
            logger.warning("密码验证失败")
        return result

    @staticmethod
    def generate_token(length: int = 32) -> str:
        """
        生成随机 Token

        Args:
            length: Token 长度（字节）

        Returns:
            随机 Token 字符串
        """
        token = secrets.token_urlsafe(length)
        logger.debug("生成新 Token，长度: {}", length)
        return token

    @staticmethod
    def generate_api_key() -> str:
        """
        生成 API Key

        Returns:
            API Key 字符串
        """
        # 生成格式: pk_live_xxxxxx
        key = f"pk_live_{secrets.token_hex(16)}"
        logger.info("生成新 API Key")
        return key

    @staticmethod
    def mask_sensitive(text: str, visible: int = 4) -> str:
        """
        脱敏处理

        将字符串中间部分替换为 *

        Args:
            text: 原始文本
            visible: 末尾保留字符数

        Returns:
            脱敏后的文本
        """
        if len(text) <= visible * 2:
            return "*" * len(text)

        masked_len = len(text) - visible * 2
        return text[:visible] + "*" * masked_len + text[-visible:]


def mask_email(email: str) -> str:
    """
    邮箱脱敏

    Args:
        email: 邮箱地址

    Returns:
        脱敏后的邮箱
    """
    parts = email.split("@")
    if len(parts) != 2:
        return Security.mask_sensitive(email)

    username, domain = parts
    masked_username = Security.mask_sensitive(username)
    return f"{masked_username}@{domain}"


def mask_phone(phone: str) -> str:
    """
    手机号脱敏

    Args:
        phone: 手机号

    Returns:
        脱敏后的手机号
    """
    if len(phone) < 7:
        return "*" * len(phone)

    return phone[:3] + "****" + phone[-4:]
