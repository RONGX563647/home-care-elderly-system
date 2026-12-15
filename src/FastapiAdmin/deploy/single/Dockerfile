# =============================================================================
# 居家养老智慧服务管理系统 —— 单容器运行镜像（后端 API + Web 管理后台 + H5）
#
# 中间件（MySQL / Redis）复用服务器上已有容器，本镜像只装应用与 nginx。
# 构建上下文由 Jenkinsfile 组装：
#   backend/   src/FastapiAdmin/backend（去掉 .venv / logs / *.db / env/.env.*）
#   web/       frontend/web/dist（Vite 产物，base=/web）
#   app/       frontend/app/dist/build/h5（uni-app H5 产物，base=/app）
#   docker/    本目录的 nginx.conf 与 entrypoint.sh
#
# 运行时配置一律由容器环境变量注入（pydantic-settings 直接读环境变量），
# 镜像里不放任何 .env.{dev,prod}，避免口令进镜像层。
# =============================================================================
FROM python:3.12-slim

ARG PIP_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple

LABEL maintainer="刘荣翔" \
      description="居家养老智慧服务管理系统（后端 + Web + H5 单容器）"

ENV TZ=Asia/Shanghai \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LANG=C.UTF-8

# 国内加速：deb.debian.org 直连很慢（实测 Jenkins 出网 ~20KB/s）
RUN set -eux; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
        sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources; \
    fi; \
    if [ -f /etc/apt/sources.list ]; then \
        sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list; \
    fi; \
    apt-get update; \
    apt-get install -y --no-install-recommends nginx-light curl ca-certificates tzdata; \
    rm -rf /var/lib/apt/lists/*; \
    rm -f /etc/nginx/sites-enabled/default /etc/nginx/conf.d/default.conf; \
    ln -snf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime; \
    echo "Asia/Shanghai" > /etc/timezone

WORKDIR /home

# 依赖先行复制：只改代码时这一层仍能命中缓存，不必重装依赖
COPY backend/requirements/ /home/requirements/
RUN pip install --no-cache-dir \
      -r /home/requirements/base.txt \
      -r /home/requirements/db/mysql.txt \
      -i ${PIP_INDEX}

# 应用代码（镜像内不含 .env.prod：后端只认容器环境变量）
COPY backend/ /home/

# 前端产物：/web 与 /app 两个子站点由同一个 nginx 提供
COPY web/ /usr/share/nginx/html/web/
COPY app/ /usr/share/nginx/html/app/

COPY docker/nginx.conf /etc/nginx/conf.d/ylms.conf
COPY docker/entrypoint.sh /entrypoint.sh

# 运行用户：容器内 nginx master 与后端都以 root 启动（nginx 要写 /var/run/nginx.pid，
# 后端要写 /home/logs 与 /home/static/upload）。该容器只在内网被 openresty 反代，
# 不对外发布端口；需要更严格隔离时可改为 USER app + 只用 8001 端口。
RUN mkdir -p /home/logs /home/static/upload \
 && chmod +x /entrypoint.sh \
 && nginx -t

EXPOSE 8680 8001

ENTRYPOINT ["/entrypoint.sh"]
