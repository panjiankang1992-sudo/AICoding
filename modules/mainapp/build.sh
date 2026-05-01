#!/usr/bin/env bash
# =============================================================================
# MainApp 一键打包脚本（Linux）
# =============================================================================
# 用法:
#   ./build.sh              # 打包 + 创建部署包
#   ./build.sh --clean      # 清理并重新打包
#   ./build.sh --package-only  # 不重新打包，仅从已有 dist/mainapp 创建部署包
#   ./build.sh --help          # 显示帮助
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

BUILD_DIR="${SCRIPT_DIR}/build"
DIST_DIR="${SCRIPT_DIR}/dist"
SPEC_FILE="${SCRIPT_DIR}/mainapp.spec"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

CLEAN=false
PACKAGE_ONLY=false

for arg in "$@"; do
    case "$arg" in
        --clean)        CLEAN=true ;;
        --package-only) PACKAGE_ONLY=true ;;
        --help)
            echo "用法: $0 [--clean] [--package-only]"
            echo "  --clean        清理并重新打包"
            echo "  --package-only 不重新打包，仅从已有 dist/mainapp 创建部署包"
            exit 0
            ;;
    esac
done

echo -e "${BLUE}============================================${NC}"
echo -e "${BLUE}  MainApp Build (Linux)${NC}"
echo -e "${BLUE}============================================${NC}"

# ---------------------------------------------------------------------------
# 清理
# ---------------------------------------------------------------------------
if [ "$CLEAN" = true ]; then
    echo -e "${YELLOW}清理旧构建...${NC}"
    rm -rf "$BUILD_DIR" "$DIST_DIR"
    echo -e "${GREEN}✅ 清理完成${NC}"
fi

# ---------------------------------------------------------------------------
# 创建部署包（公共函数）
# ---------------------------------------------------------------------------
create_deploy_package() {
    local OUTPUT_DIR="${DIST_DIR}/mainapp"

    if [ ! -d "$OUTPUT_DIR" ]; then
        echo -e "${RED}❌ 未找到构建输出: $OUTPUT_DIR${NC}"
        echo -e "${RED}   请先执行打包（不带 --package-only）${NC}"
        exit 1
    fi

    local EXECUTABLE=""
    if [ -f "${OUTPUT_DIR}/mainapp" ]; then
        EXECUTABLE="${OUTPUT_DIR}/mainapp"
    elif [ -f "${OUTPUT_DIR}/mainapp.exe" ]; then
        EXECUTABLE="${OUTPUT_DIR}/mainapp.exe"
    else
        echo -e "${RED}❌ 未在 $OUTPUT_DIR 中找到 mainapp 可执行文件${NC}"
        exit 1
    fi

    echo -e "${BLUE}创建部署包...${NC}"
    TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
    PACKAGE_DIR="${DIST_DIR}/mainapp-deploy-${TIMESTAMP}"
    mkdir -p "$PACKAGE_DIR"

    # 复制可执行文件和所有依赖
    cp -r "${OUTPUT_DIR}"/* "$PACKAGE_DIR/" 2>/dev/null || true

    # 复制配置文件模板
    mkdir -p "$PACKAGE_DIR/config"
    if [ -f "${SCRIPT_DIR}/config/config.yaml" ]; then
        cp "${SCRIPT_DIR}/config/config.yaml" "$PACKAGE_DIR/config/"
    fi

    # 创建日志目录
    mkdir -p "$PACKAGE_DIR/log"

    # 复制启动/停止脚本
    mkdir -p "$PACKAGE_DIR/bin"
    cp "${SCRIPT_DIR}/deploy/start.sh" "$PACKAGE_DIR/bin/start.sh"
    cp "${SCRIPT_DIR}/deploy/stop.sh" "$PACKAGE_DIR/bin/stop.sh"
    chmod +x "$PACKAGE_DIR/bin/"*.sh
    chmod +x "$PACKAGE_DIR/mainapp" 2>/dev/null || true
    chmod +x "$PACKAGE_DIR/mainapp.exe" 2>/dev/null || true

    # 复制 systemd 服务文件
    mkdir -p "$PACKAGE_DIR/systemd"
    cp "${SCRIPT_DIR}/deploy/"*.service "$PACKAGE_DIR/systemd/" 2>/dev/null || true

    # 打包为 tar.gz
    TAR_FILE="${DIST_DIR}/mainapp-${TIMESTAMP}.tar.gz"
    cd "$DIST_DIR"
    tar -czf "$TAR_FILE" "$(basename "$PACKAGE_DIR")"

    echo ""
    echo -e "${GREEN}============================================${NC}"
    echo -e "${GREEN}  ✅ 部署包已创建${NC}"
    echo -e "${GREEN}============================================${NC}"
    echo ""
    echo -e "部署包: ${GREEN}$TAR_FILE${NC}"
    echo -e "大小:   ${GREEN}$(du -sh "$TAR_FILE" | cut -f1)${NC}"
    echo -e "目录:   ${GREEN}$PACKAGE_DIR${NC}"
    echo ""
    echo "部署方式:"
    echo "  1. 上传:    scp $TAR_FILE user@server:/opt/"
    echo "  2. 解压:    tar -xzf mainapp-*.tar.gz"
    echo "  3. 编辑配置: vi config/config.yaml"
    echo "  4. 启动:    cd mainapp-deploy-* && bin/start.sh http"
    echo "  5. 停止:    bin/stop.sh"
    echo ""
    echo "Systemd 服务安装 (可选):"
    echo "  sudo cp systemd/*.service /etc/systemd/system/"
    echo "  sudo systemctl daemon-reload"
    echo "  sudo systemctl enable --now mainapp-http"
}

# ---------------------------------------------------------------------------
# 仅创建部署包（跳过构建）
# ---------------------------------------------------------------------------
if [ "$PACKAGE_ONLY" = true ]; then
    create_deploy_package
    exit 0
fi

# ---------------------------------------------------------------------------
# Linux 构建流程
# ---------------------------------------------------------------------------
echo -e "${GREEN}Linux PyInstaller 构建...${NC}"

# 检查 Python
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo -e "${RED}❌ 未找到 Python，请先安装 Python 3.10+${NC}"
    exit 1
fi

PYTHON="python3"
if ! command -v python3 &> /dev/null; then
    PYTHON="python"
fi

echo -e "${BLUE}使用 Python: $PYTHON${NC}"

# 检查并安装 PyInstaller
if ! $PYTHON -c "import PyInstaller" &> /dev/null; then
    echo -e "${YELLOW}安装 PyInstaller...${NC}"
    $PYTHON -m pip install pyinstaller --quiet
fi

# 安装依赖
echo -e "${YELLOW}安装项目依赖...${NC}"
$PYTHON -m pip install -r requirements.txt --quiet 2>/dev/null || \
    $PYTHON -m pip install fastmcp uvicorn fastapi pydantic mysql-connector-python pymysql PyYAML cryptography APScheduler flask openai tenacity httpx --quiet

# 执行打包
echo -e "${YELLOW}执行 PyInstaller 打包...${NC}"
$PYTHON -m PyInstaller mainapp.spec --noconfirm

# 检查结果
if [ ! -f "${DIST_DIR}/mainapp/mainapp" ] && [ ! -f "${DIST_DIR}/mainapp/mainapp.exe" ]; then
    echo -e "${RED}❌ 构建失败，请检查上方日志${NC}"
    exit 1
fi

EXECUTABLE="${DIST_DIR}/mainapp/mainapp"
if [ -f "${DIST_DIR}/mainapp/mainapp.exe" ]; then
    EXECUTABLE="${DIST_DIR}/mainapp/mainapp.exe"
fi

echo -e "${GREEN}✅ 构建成功: ${EXECUTABLE}${NC}"
echo -e "总大小: ${GREEN}$(du -sh "${DIST_DIR}/mainapp" | cut -f1)${NC}"

# 创建部署包
create_deploy_package