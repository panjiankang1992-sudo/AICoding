"""
用户 API 路由

展示如何在 API 层使用日志组件
"""
from __future__ import annotations

from flask import Blueprint, jsonify, request
from src.core.logger import logger

# 创建 Blueprint
user_bp = Blueprint("user", __name__, url_prefix="/api/v1/users")


@user_bp.route("/", methods=["GET"])
def list_users():
    """
    获取用户列表

    Returns:
        用户列表 JSON
    """
    logger.info("获取用户列表")
    users = [
        {"id": 1, "name": "张三", "email": "zhangsan@example.com"},
        {"id": 2, "name": "李四", "email": "lisi@example.com"},
    ]
    return jsonify({"code": 0, "data": users})


@user_bp.route("/<int:user_id>", methods=["GET"])
def get_user(user_id: int):
    """
    获取单个用户信息

    Args:
        user_id: 用户 ID

    Returns:
        用户信息 JSON
    """
    logger.debug("获取用户信息: user_id={}", user_id)
    user = {"id": user_id, "name": "张三", "email": "zhangsan@example.com"}
    return jsonify({"code": 0, "data": user})


@user_bp.route("/", methods=["POST"])
def create_user():
    """
    创建新用户

    获取 JSON 请求体中的用户信息

    Returns:
        创建结果 JSON
    """
    data = request.get_json()
    name = data.get("name", "")
    email = data.get("email", "")

    logger.info("创建新用户: name={}, email={}", name, email)

    # 模拟创建用户
    new_user = {"id": 100, "name": name, "email": email}
    return jsonify({"code": 0, "data": new_user, "message": "创建成功"})


@user_bp.route("/<int:user_id>", methods=["PUT"])
def update_user(user_id: int):
    """
    更新用户信息

    Args:
        user_id: 用户 ID

    Returns:
        更新结果 JSON
    """
    data = request.get_json()
    logger.info("更新用户信息: user_id={}, data={}", user_id, data)

    return jsonify({"code": 0, "message": "更新成功"})


@user_bp.route("/<int:user_id>", methods=["DELETE"])
def delete_user(user_id: int):
    """
    删除用户

    Args:
        user_id: 用户 ID

    Returns:
        删除结果 JSON
    """
    logger.warning("删除用户: user_id={}", user_id)
    return jsonify({"code": 0, "message": "删除成功"})
