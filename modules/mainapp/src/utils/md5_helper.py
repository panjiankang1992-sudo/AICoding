from __future__ import annotations

import hashlib
from pathlib import Path

from src.core.logger import logger

# 逐块读取的块大小（8KB）
CHUNK_SIZE = 8192


def calculate_file_md5(file_path: Path) -> str | None:
    """
    计算文件的 MD5 哈希值

    使用逐块读取方式，不将整个文件加载到内存，支持大文件计算。

    Args:
        file_path: 文件路径

    Returns:
        MD5 哈希值（32位十六进制字符串），计算失败返回 None
    """
    md5_hash = hashlib.md5()

    try:
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                md5_hash.update(chunk)
        return md5_hash.hexdigest()
    except PermissionError as e:
        logger.warning("计算MD5失败（权限不足）: %s - %s", file_path, e)
        return None
    except FileNotFoundError as e:
        logger.warning("计算MD5失败（文件不存在）: %s - %s", file_path, e)
        return None
    except OSError as e:
        logger.warning("计算MD5失败（IO错误）: %s - %s", file_path, e)
        return None
    except Exception as e:
        logger.error("计算MD5时发生未知错误: %s - %s", file_path, e)
        return None


def calculate_file_md5_with_progress(file_path: Path) -> str | None:
    """
    计算文件的 MD5 哈希值（带进度日志）

    与 calculate_file_md5 相同，但对大文件会输出进度信息。

    Args:
        file_path: 文件路径

    Returns:
        MD5 哈希值（32位十六进制字符串），计算失败返回 None
    """
    md5_hash = hashlib.md5()
    total_read = 0
    file_size: int = 0

    try:
        file_size = file_path.stat().st_size
    except OSError:
        pass

    try:
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                md5_hash.update(chunk)
                total_read += len(chunk)

                # 每 100MB 输出一次进度
                if file_size > 100 * 1024 * 1024:
                    if total_read % (100 * 1024 * 1024) < CHUNK_SIZE:
                        progress = (
                            (total_read / file_size) * 100 if file_size > 0 else 0
                        )
                        logger.debug(
                            "MD5计算进度: %.1f%% (%d/%d)",
                            progress,
                            total_read,
                            file_size,
                        )

        return md5_hash.hexdigest()
    except PermissionError as e:
        logger.warning("计算MD5失败（权限不足）: %s - %s", file_path, e)
        return None
    except FileNotFoundError as e:
        logger.warning("计算MD5失败（文件不存在）: %s - %s", file_path, e)
        return None
    except OSError as e:
        logger.warning("计算MD5失败（IO错误）: %s - %s", file_path, e)
        return None
    except Exception as e:
        logger.error("计算MD5时发生未知错误: %s - %s", file_path, e)
        return None