# Python 公共组件库 Dockerfile
# 基于 Python 3.8+ 官方镜像构建

FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# 安装依赖（无需外部依赖，仅用于开发）
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY . /app/

# 安装项目（开发模式）
RUN pip install -e ".[dev]"

# 创建日志目录
RUN mkdir -p /app/log

# 暴露端口（如有 API 服务）
EXPOSE 8000

# 默认启动命令
CMD ["python", "-c", "from src.core.logger import logger; logger.info('应用启动')"]
