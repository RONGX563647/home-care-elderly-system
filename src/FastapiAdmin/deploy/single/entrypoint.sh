#!/bin/sh
# =============================================================================
# 单容器启动脚本：uvicorn(8001) + nginx(8680)
#
# 任何一个进程退出，容器就退出（exec nginx 作为前台主进程，后端异常时由
# 健康检查/后台看门狗把容器带下去），避免「nginx 活着但后端已死」的假健康。
# =============================================================================
set -e

: "${DATABASE_HOST:? 容器启动失败：DATABASE_HOST 未设置（服务器已有 MySQL 容器名或内网地址）}"
: "${DATABASE_NAME:? 容器启动失败：DATABASE_NAME 未设置}"
: "${REDIS_HOST:? 容器启动失败：REDIS_HOST 未设置}"
: "${SECRET_KEY:? 容器启动失败：SECRET_KEY 未设置（openssl rand -hex 32）}"

echo "============================================"
echo " 居家养老智慧服务管理系统"
echo " Web 管理后台: http://0.0.0.0:8680/web/"
echo " H5 移动端:    http://0.0.0.0:8680/app/"
echo " 后端 API:     0.0.0.0:8001（容器内，经 nginx 反代）"
echo " MySQL:        ${DATABASE_HOST}:${DATABASE_PORT:-3306}/${DATABASE_NAME}"
echo " Redis:        ${REDIS_HOST}:${REDIS_PORT:-6379} db=${REDIS_DB_NAME:-1}"
echo " 时间:         $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "============================================"

echo "[1/3] 启动后端 uvicorn..."
cd /home
# 以后台进程启动；PID 留存给看门狗。sudo/root 下也可直接 su app
PYTHONIOENCODING=utf-8 python main.py run >/home/logs/stdout.log 2>&1 &
BACKEND_PID=$!

echo "[2/3] 等待后端健康（DB + Redis 都要通）..."
READY=0
for i in $(seq 1 60); do
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        echo "  后端进程已退出 ✗ —— 最近日志："
        tail -n 60 /home/logs/stdout.log /home/logs/fastapiadmin.log 2>/dev/null || true
        exit 1
    fi
    if curl -fsS "http://127.0.0.1:8001/monitor/health/check" >/tmp/health.json 2>/dev/null; then
        echo "  后端就绪 ✓ $(cat /tmp/health.json)"
        READY=1
        break
    fi
    echo "  等待中... ($i/60)"
    sleep 1
done
if [ "$READY" != "1" ]; then
    echo "  后端 60s 内未就绪 ✗ —— 最近日志："
    tail -n 60 /home/logs/stdout.log /home/logs/fastapiadmin.log 2>/dev/null || true
    exit 1
fi

# 看门狗：后端退出时给 nginx 发 TERM，容器随之退出（而不是留个空壳）
( while kill -0 "$BACKEND_PID" 2>/dev/null; do sleep 5; done
  echo "[watchdog] 后端进程已退出，停止 nginx"
  kill -TERM "$(cat /var/run/nginx.pid 2>/dev/null)" 2>/dev/null || true
) &

echo "[3/3] 启动 nginx..."
exec nginx -g "daemon off;"
