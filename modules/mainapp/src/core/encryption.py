"""
加密模块便捷接口

提供模块级别的 encrypt() 和 decrypt() 函数，
封装 EncryptionService 单例实例。
"""
from __future__ import annotations

from src.services.encryption.encryption_service import EncryptionService

# 创建全局单例实例
_encryption_service = EncryptionService()


def encrypt(plaintext: str) -> str:
    """
    加密明文字符串

    Args:
        plaintext: 待加密的明文字符串

    Returns:
        str: 加密后的密文字符串
    """
    return _encryption_service.encrypt(plaintext)


def decrypt(ciphertext: str) -> str:
    """
    解密密文字符串

    Args:
        ciphertext: 待解密的 Fernet 密文字符串

    Returns:
        str: 解密后的原始明文
    """
    return _encryption_service.decrypt(ciphertext)


def is_configured() -> bool:
    """
    检查加密服务是否已配置

    Returns:
        bool: 加密密钥是否可用
    """
    return _encryption_service.is_configured()
