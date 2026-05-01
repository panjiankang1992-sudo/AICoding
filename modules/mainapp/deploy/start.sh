#!/usr/bin/env bash
# =============================================================================
# MainApp 服务启动脚本（后台运行）
# =============================================================================
# 用法:
#   ./start.sh http          # 后台启动 REST HTTP 服务 (端口 29310)
#   ./start.sh mysql-mcp     # 后台启动 MySQL MCP 服务 (端口 29311)
#   ./start.sh pikpak-mcp    # 后台启动 PikPak MCP 服务 (端口 29312)
#   ./start.sh common-mcp    # 后台启动 Common MCP 服务 (端口 29313)
#   ./start.sh all           # 后台启动所有服务
#   ./start.sh status        # 查看服务运行状态
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_DIR="$APP_DIR/run"

# 确保 PID 目录存在
mkdir -p "$PID_DIR"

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

# 可执行文件路径
MAINAPP="${APP_DIR}/mainapp"

# 如果没有可执行文件，尝试用 Python 运行
if [ ! -f "$MAINAPP" ]; then
    MAINAPP="python -m src"
fi

# 日志目录
LOG_DIR="$APP_DIR/log"
mkdir -p "$LOG_DIR"

start_service() {
    local service="$1"
    local port="$2"
    local pid_file="$PID_DIR/mainapp-${service}.pid"
    local log_file="$LOG_DIR/mainapp-${service}.log"

    # 检查是否已在运行
    if [ -f "$pid_file" ]; then
        local old_pid
        old_pid=$(cat "$pid_file" 2>/dev/null || true)
        if [ -n "$old_pid" ] && kill -0 "$old_pid" 2>/dev/null; then
            echo -e "${YELLOW}⚠️  mainapp-${service} 已在运行 (PID: ${old_pid}, 端口: ${port})${NC}"
            return 1
        fi
        # PID 文件存在但进程不在，清理
        rm -f "$pid_file"
    fi

    echo -e "${GREEN}启动 mainapp-${service} (端口 ${port})...${NC}"

    # 后台运行，输出重定向到日志
    nohup $MAINAPP "$service" >> "$log_file" 2>&1 &
    local pid=$!

    # 写入 PID 文件
    echo "$pid" > "$pid_file"

    # 等待启动，检查进程是否存活
    sleep 1
    if kill -0 "$pid" 2>/dev/null; then
        echo -e "${GREEN}✅ mainapp-${service} 已启动 (PID: ${pid}, 端口: ${port})${NC}"
        echo -e "   日志: tail -f ${log_file}"
    else
        echo -e "${RED}❌ mainapp-${service} 启动失败，请查看日志: ${log_file}${NC}"
        rm -f "$pid_file"
        return 1
    fi
}

start_all() {
    echo -e "${GREEN}启动所有 MainApp 服务...${NC}"
    for service in http mysql-mcp common-mcp; do
        start_service "$service" "${SERVICE_MAP[$service]}"
    done
}

show_status() {
    echo -e "${GREEN}============================================${NC}"
    echo -e "${GREEN}  MainApp 服务状态${NC}"
    echo -e "${GREEN}============================================${NC}"
    echo ""

    local any_running=false

    for service in http mysql-mcp common-mcp; do
        local port="${SERVICE_MAP[$service]}"
        local pid_file="$PID_DIR/mainapp-${service}.pid"

        if [ -f "$pid_file" ]; then
            local pid
            pid=$(cat "$pid_file" 2>/dev/null || true)
            if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
                echo -e "  ${GREEN}●${NC} mainapp-${service}  PID: ${pid}  端口: ${port}"
                any_running=true
                continue
            fi
        fi

        # 检查端口是否被占用（可能通过 systemd 启动）
        local port_pid
        port_pid=$(lsof -ti:"$port" 2>/dev/null || true)
        if [ -n "$port_pid" ]; then
            echo -e "  ${GREEN}●${NC} mainapp-${service}  PID: ${port_pid}  端口: ${port} (非 PID 文件管理)"
            any_running=true
        else
            echo -e "  ${RED}○${NC} mainapp-${service}  未运行"
        fi
    done

    if [ "$any_running" = true ]; then
        echo ""
        echo "端口分配:"
        echo "  http:       http://127.0.0.1:29310"
        echo "  mysql-mcp:  http://127.0.0.1:29311/mcp"
        echo "  common-mcp: http://127.0.0.1:29313/mcp"
    fi
}

# =============================================================================
# 主逻辑
# =============================================================================

case "${1:-}" in
    status)
        show_status
        ;;
    all)
        start_all
        ;;
    http|mysql-mcp|common-mcp)
        start_service "$1" "${SERVICE_MAP[$1]}"
        ;;
    --help|-h)
        echo "用法: $0 [服务名|命令]"
        echo ""
        echo "服务名:"
        echo "  http          后台启动 REST HTTP 服务 (端口 29310)"
        echo "  mysql-mcp     后台启动 MySQL MCP 服务 (端口 29311)"
        echo "  common-mcp     后台启动 Common MCP 服务 (端口 29313)"
        echo "  all           后台启动所有服务"
        echo ""
        echo "命令:"
        echo "  status        查看服务运行状态"
        echo ""
        echo "PID 文件目录: $PID_DIR/"
        echo "日志文件目录: $LOG_DIR/"
        ;;
    *)
        echo -e "${RED}错误: 未知参数 '$1'${NC}"
        echo "运行 '$0 --help' 查看可用命令"
        exit 1
        ;;
esac