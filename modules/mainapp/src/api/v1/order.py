"""
订单 API 路由

展示如何在 API 层使用日志组件
"""
from __future__ import annotations

from flask import Blueprint, jsonify, request
from src.core.logger import logger

# 创建 Blueprint
order_bp = Blueprint("order", __name__, url_prefix="/api/v1/orders")


@order_bp.route("/", methods=["GET"])
def list_orders():
    """
    获取订单列表

    Query Parameters:
        user_id: 可选的用户 ID，用于筛选该用户的订单

    Returns:
        订单列表 JSON
    """
    user_id = request.args.get("user_id")
    if user_id:
        logger.info("获取用户 {} 的订单列表", user_id)
    else:
        logger.info("获取所有订单列表")

    orders = [
        {"id": 1, "user_id": 1, "amount": 99.99, "status": "completed"},
        {"id": 2, "user_id": 1, "amount": 199.99, "status": "pending"},
        {"id": 3, "user_id": 2, "amount": 299.99, "status": "completed"},
    ]
    return jsonify({"code": 0, "data": orders})


@order_bp.route("/<int:order_id>", methods=["GET"])
def get_order(order_id: int):
    """
    获取单个订单详情

    Args:
        order_id: 订单 ID

    Returns:
        订单详情 JSON
    """
    logger.debug("获取订单详情: order_id={}", order_id)
    order = {
        "id": order_id,
        "user_id": 1,
        "amount": 99.99,
        "status": "completed",
        "items": [{"product_id": 1, "name": "商品A", "quantity": 2, "price": 49.99}],
    }
    return jsonify({"code": 0, "data": order})


@order_bp.route("/", methods=["POST"])
def create_order():
    """
    创建新订单

    获取 JSON 请求体中的订单信息

    Returns:
        创建结果 JSON
    """
    data = request.get_json()
    user_id = data.get("user_id")
    items = data.get("items", [])

    logger.info("创建新订单: user_id={}, items_count={}", user_id, len(items))

    # 模拟创建订单
    new_order = {"id": 100, "user_id": user_id, "status": "pending"}
    return jsonify({"code": 0, "data": new_order, "message": "创建成功"})


@order_bp.route("/<int:order_id>/cancel", methods=["POST"])
def cancel_order(order_id: int):
    """
    取消订单

    Args:
        order_id: 订单 ID

    Returns:
        取消结果 JSON
    """
    logger.warning("取消订单: order_id={}", order_id)
    return jsonify({"code": 0, "message": "订单已取消"})
