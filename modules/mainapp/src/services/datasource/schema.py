"""
数据源配置表 Schema

定义 datasource_config 表结构，用于将数据源配置从 JSON 文件迁移到数据库。
"""
from __future__ import annotations

# 数据源配置表 DDL
DATASOURCE_CONFIG_DDL = """
CREATE TABLE IF NOT EXISTS datasource_config (
    id INT NOT NULL AUTO_INCREMENT COMMENT '主键',
    name VARCHAR(64) NOT NULL COMMENT '数据源名称（唯一标识）',
    environment VARCHAR(16) NOT NULL DEFAULT 'dev' COMMENT '环境类型: dev/test/prod',
    type VARCHAR(32) NOT NULL DEFAULT 'mysql' COMMENT '数据源类型',
    host VARCHAR(255) NOT NULL DEFAULT 'localhost' COMMENT '主机地址',
    port INT NOT NULL DEFAULT 3306 COMMENT '端口号',
    user VARCHAR(128) NOT NULL DEFAULT 'root' COMMENT '用户名',
    password TEXT NOT NULL COMMENT '密码（Fernet加密密文）',
    `database` VARCHAR(128) NOT NULL DEFAULT '' COMMENT '数据库名',
    description VARCHAR(512) NOT NULL DEFAULT '' COMMENT '数据源描述',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_name (name),
    KEY idx_environment (environment)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据源配置表'
"""