"""
数据源配置迁移工具

将 config.yaml 中的 MySQL 配置迁移到 datasource_list.json，
并将明文密码加密为 Fernet 密文。

使用方式:
    # 生成加密密钥
    python -m src.services.datasource.migration --generate-key

    # 预览迁移（dry-run 模式）
    python -m src.services.datasource.migration --dry-run

    # 执行迁移
    python -m src.services.datasource.migration
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import yaml

# 确保项目根目录在 sys.path 中
_project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from src.services.encryption.encryption_service import EncryptionService
from src.core.config import Config


def get_config_path() -> str:
    """获取 config.yaml 的路径"""
    # 使用 Config 类的路径检测逻辑
    config_instance = Config()
    config_dir = config_instance._get_config_dir()
    return os.path.join(config_dir, "config.yaml")


def get_datasource_path() -> str:
    """获取 datasource_list.json 的路径"""
    config_instance = Config()
    config_dir = config_instance._get_config_dir()
    return os.path.join(config_dir, "datasource_list.json")


def generate_key(args):
    """生成 Fernet 密钥并更新 config.yaml"""
    config_path = get_config_path()

    # 检查现有密钥
    Config.reload()
    existing_key = Config.get("encryption.salt", "")
    if existing_key:
        print(f"警告: config.yaml 中已存在 encryption.salt 密钥")
        print(f"  现有密钥: {existing_key[:10]}...{existing_key[-4:]}")
        print(f"  重新生成密钥将导致所有已加密数据无法解密！")
        response = input("确定要重新生成密钥吗？(yes/no): ").strip().lower()
        if response not in ("yes", "y"):
            print("已取消密钥生成")
            return

    key = EncryptionService.generate_key()
    print(f"生成的 Fernet 密钥: {key}")

    # 读取现有配置
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    # 更新 encryption.salt
    if "encryption" not in config:
        config["encryption"] = {}
    config["encryption"]["salt"] = key

    # 写回配置
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(
            config, f, default_flow_style=False, allow_unicode=True, sort_keys=False
        )

    print(f"已将密钥写入 {config_path} 的 encryption.salt 字段")
    print(f"注意: 如果有已加密的数据，需要使用新密钥重新加密")


def migrate(args):
    """执行数据源迁移"""
    config_path = get_config_path()
    datasource_path = get_datasource_path()

    # 重新初始化 Config 以确保加载最新配置
    Config.reload()

    # 检查加密服务是否配置
    encryption_service = EncryptionService()
    if not encryption_service.is_configured():
        print("错误: 加密密钥未配置。请先运行 --generate-key 生成密钥")
        return

    # 读取 config.yaml
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}

    mysql_config = config.get("mysql", {})
    if not mysql_config:
        print("错误: config.yaml 中未找到 mysql 配置段")
        return

    # 构建数据源列表
    datasource_list = []

    # 默认数据源 (来自 mysql.default)
    default_config = mysql_config.get("default", {})
    if default_config:
        default_password = default_config.get("password", "")
        encrypted_password = (
            encryption_service.encrypt(default_password) if default_password else ""
        )

        datasource_list.append(
            {
                "name": "default",
                "environment": "dev",
                "type": "mysql",
                "host": default_config.get("host", "localhost"),
                "port": default_config.get("port", 3306),
                "user": default_config.get("user", "root"),
                "password": encrypted_password,
                "database": default_config.get("database", ""),
                "description": "开发环境-默认数据库",
            }
        )

    # sales_order 数据源 (从 JDBC 信息创建)
    sales_order_password = default_config.get("password", "YUyutian/1015")
    encrypted_sales_password = (
        encryption_service.encrypt(sales_order_password) if sales_order_password else ""
    )

    datasource_list.append(
        {
            "name": "sales_order",
            "environment": "dev",
            "type": "mysql",
            "host": "192.168.1.8",
            "port": 3306,
            "user": "root",
            "password": encrypted_sales_password,
            "database": "sales_order",
            "description": "开发环境-销售订单数据库",
        }
    )

    # dry-run 模式只预览，不写入
    if args.dry_run:
        print("\n=== DRY RUN 模式 ===")
        print(f"将创建: {datasource_path}")
        print(f"数据源数量: {len(datasource_list)}")
        for ds in datasource_list:
            print(
                f"  - {ds['name']}: {ds['host']}:{ds['port']}/{ds['database']} ({ds['environment']})"
            )
            print(f"    密码: {ds['password'][:20]}... (已加密)")
        print("\n将更新 config.yaml 中的密码为加密形式")
        return

    # 写入 datasource_list.json
    config_dir = os.path.dirname(datasource_path)
    os.makedirs(config_dir, exist_ok=True)

    with open(datasource_path, "w", encoding="utf-8") as f:
        json.dump(datasource_list, f, ensure_ascii=False, indent=2)

    print(f"已创建数据源配置文件: {datasource_path}")
    print(f"数据源数量: {len(datasource_list)}")
    for ds in datasource_list:
        print(
            f"  - {ds['name']}: {ds['host']}:{ds['port']}/{ds['database']} ({ds['environment']})"
        )

    # 更新 config.yaml 中的密码为加密形式
    if default_config and "password" in default_config:
        original_password = default_config["password"]
        # 检查是否已经是 Fernet 密文
        if not original_password.startswith("gAAAAAB"):
            encrypted_password = encryption_service.encrypt(original_password)
            config["mysql"]["default"]["password"] = encrypted_password

            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(
                    config,
                    f,
                    default_flow_style=False,
                    allow_unicode=True,
                    sort_keys=False,
                )

            print(f"\n已更新 config.yaml 中的密码为加密形式")

    print("\n迁移完成!")


def main():
    parser = argparse.ArgumentParser(description="数据源配置迁移工具")
    parser.add_argument(
        "--generate-key",
        action="store_true",
        help="生成 Fernet 加密密钥并写入 config.yaml",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="预览迁移，不实际修改文件"
    )

    args = parser.parse_args()

    if args.generate_key:
        generate_key(args)
    else:
        migrate(args)


if __name__ == "__main__":
    main()
