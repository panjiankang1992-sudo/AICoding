"""
加密服务核心

提供基于 Fernet 的对称加解密功能，密钥从 config.yaml 的 encryption.salt 加载。
"""
from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken
from src.core.config import Config
from src.core.logger import logger


class EncryptionService:
    """
    加密服务类

    使用 Fernet（AES-128-CBC + HMAC-SHA256）对称加密，
    密钥存储在 config.yaml 的 encryption.salt 字段中。
    """

    _instance = None
    _fernet = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """初始化加密服务，从配置加载密钥"""
        if self._fernet is not None:
            return

        salt = Config.get("encryption.salt", "")
        if not salt:
            logger.warning("加密密钥未配置 (encryption.salt)，加解密功能不可用")
            self._fernet = None
            return

        try:
            # Fernet key 必须是 32 字节 base64 编码的 URL-safe 字符串
            self._fernet = Fernet(salt.encode() if isinstance(salt, str) else salt)
            logger.info("加密服务初始化成功")
        except Exception as e:
            logger.error(f"加密密钥格式无效: {str(e)}")
            self._fernet = None

    @staticmethod
    def generate_key() -> str:
        """
        生成新的 Fernet 密钥

        Returns:
            str: URL-safe base64 编码的 Fernet 密钥字符串
        """
        return Fernet.generate_key().decode("utf-8")

    def encrypt(self, plaintext: str) -> str:
        """
        加密明文字符串

        Args:
            plaintext: 待加密的明文字符串

        Returns:
            str: 加密后的密文字符串（URL-safe base64）

        Raises:
            ValueError: 明文为空或加密密钥未配置
            Exception: 加密过程中的其他错误
        """
        if not plaintext:
            raise ValueError("明文不能为空")

        if self._fernet is None:
            raise ValueError("加密密钥未配置，请在 config.yaml 中设置 encryption.salt")

        try:
            ciphertext = self._fernet.encrypt(plaintext.encode("utf-8"))
            result = ciphertext.decode("utf-8")
            logger.debug("加密成功，明文长度: %d", len(plaintext))
            return result
        except Exception as e:
            logger.error(f"加密失败: {str(e)}")
            raise Exception(f"加密失败: {str(e)}")

    def decrypt(self, ciphertext: str) -> str:
        """
        解密密文字符串

        Args:
            ciphertext: 待解密的 Fernet 密文字符串

        Returns:
            str: 解密后的原始明文

        Raises:
            ValueError: 密文为空或加密密钥未配置
            InvalidToken: 密文格式无效或密钥不匹配
            Exception: 解密过程中的其他错误
        """
        if not ciphertext:
            raise ValueError("密文不能为空")

        if self._fernet is None:
            raise ValueError("加密密钥未配置，请在 config.yaml 中设置 encryption.salt")

        try:
            plaintext = self._fernet.decrypt(ciphertext.encode("utf-8"))
            result = plaintext.decode("utf-8")
            logger.debug("解密成功")
            return result
        except InvalidToken:
            logger.error("解密失败：密文格式无效或加密密钥不匹配")
            raise ValueError("密文格式无效或加密密钥不匹配")
        except Exception as e:
            logger.error(f"解密失败: {str(e)}")
            raise Exception(f"解密失败: {str(e)}")

    def is_configured(self) -> bool:
        """
        检查加密服务是否已配置

        Returns:
            bool: 加密密钥是否可用
        """
        return self._fernet is not None

    @classmethod
    def reset(cls):
        """
        重置单例实例（用于配置变更后重新初始化）
        """
        cls._fernet = None
        cls._instance = None
