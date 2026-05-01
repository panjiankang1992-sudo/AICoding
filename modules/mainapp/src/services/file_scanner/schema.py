"""
文件扫描记录 - 数据库表结构定义

提供 file_record 表的 DDL 语句，用于自动建表
"""
from __future__ import annotations

from src.core.logger import logger

# file_record 表的建表语句
# 注意: utf8mb4 每字符4字节, UNIQUE KEY 最大 3072 字节
# VARCHAR(768) = 768*4 = 3072 字节, 刚好满足限制
FILE_RECORD_DDL = """
CREATE TABLE IF NOT EXISTS `file_record` (
    `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键',
    `file_name` VARCHAR(255) NOT NULL COMMENT '文件名（含扩展名）',
    `file_path` VARCHAR(768) NOT NULL COMMENT '文件完整路径',
    `file_size` BIGINT NOT NULL DEFAULT 0 COMMENT '文件大小（字节）',
    `md5` VARCHAR(32) NOT NULL COMMENT 'MD5哈希值',
    `tags` VARCHAR(1024) DEFAULT '' COMMENT '标签（预留，逗号分隔）',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_file_path` (`file_path`),
    KEY `idx_md5` (`md5`),
    KEY `idx_file_name` (`file_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文件扫描记录表'
"""


def get_create_table_sql() -> str:
    """
    获取建表 SQL 语句

    Returns:
        CREATE TABLE IF NOT EXISTS SQL 语句
    """
    return FILE_RECORD_DDL.strip()
