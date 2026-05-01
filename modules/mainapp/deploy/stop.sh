#!/usr/bin/env bash
# =============================================================================
# MainApp 服务停止脚本
# =============================================================================
# 用法:
#   ./stop.sh              # 停止所有 mainapp 进程
#   ./stop.sh http         # 停止 REST HTTP 服务
#   ./stop.sh mysql-mcp   # 停止 MySQL MCP 服务
#   ./stop.sh all          # 停止所有 mainapp 进程
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_DIR="$APP_DIR/run"

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 服务映射
declare -A SERVICE_MAP=(
    ["http"]="29310"
    ["mysql-mcp"]="29311"
    ["common-mcp"]="29313"
)

stop_service() {
    local service="$1"
    local port="$2"
    local pid_file="$PID_DIR/mainapp-${service}.pid"
    local stopped=false

    # 方式1: 通过 PID 文件停止
    if [ -f "$pid_file" ]; then
        local pid
        pid=$(cat "$pid_file" 2>/dev/null || true)
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null
            # 等待进程退出
            local retry=0
            while [ $retry -lt 10 ] && kill -0 "$pid" 2>/dev/null; do
                sleep 1
                retry=$((retry + 1))
            done
            if kill -0 "$pid" 2>/dev/null; then
                kill -9 "$pid" 2>/dev/null || true
            fi
            echo -e "${GREEN}✅ mainapp-${service} 已停止 (PID: ${pid})${NC}"
            stopped=true
        fi
        rm -f "$pid_file"
    fi

    # 方式2: 通过端口查找进程停止
    if [ "$stopped" = false ]; then
        local pid
        pid=$(lsof -ti:"$port" 2>/dev/null || true)
        if [ -n "$pid" ]; then
            kill "$pid" 2>/dev/null
            echo -e "${GREEN}✅ mainapp-${service} 已停止 (PID: ${pid}, 端口: ${port})${NC}"
            stopped=true
        fi
    fi

    if [ "$stopped" = false ]; then
        echo -e "${YELLOW}⚠️  mainapp-${service} 未在运行${NC}"
    fi
}

stop_all() {
    echo -e "${YELLOW}停止所有 MainApp 服务...${NC}"
    for service in http mysql-mcp common-mcp; do
        stop_service "$service" "${SERVICE_MAP[$service]}"
    done
}

# =============================================================================
# 主逻辑
# =============================================================================

case "${1:-all}" in
    all)
        stop_all
        ;;
    http|mysql-mcp|common-mcp)
        stop_service "$1" "${SERVICE_MAP[$1]}"
        ;;
    --help|-h)
        echo "用法: $0 [服务名]"
        echo ""
        echo "服务名:"
        echo "  http          停止 REST HTTP 服务"
        echo "  mysql-mcp     停止 MySQL MCP 服务"
        echo "  common-mcp     停止 Common MCP 服务"
        echo "  all           停止所有服务 (默认)"
        ;;
    *)
        echo -e "${RED}错误: 未知服务 '$1'${NC}"
        echo "可用服务: http, mysql-mcp, common-mcp, all"
        exit 1
        ;;
esac