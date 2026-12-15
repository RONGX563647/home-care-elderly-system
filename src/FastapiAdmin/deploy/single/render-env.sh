#!/usr/bin/env bash
# =============================================================================
# 在 111 服务器上生成 /opt/ylms/.env
#
# 用法：MYSQL_C=1Panel-mysql-VDKo REDIS_C=1Panel-redis-RrQu APP_ENV=prod \
#         render-env.sh <env.template> <输出 .env 路径>
#
# 为什么单独成脚本（不写在 Jenkinsfile 的 sh 块里）：
#   Jenkinsfile 的 '''...''' 会被 Groovy 处理转义符，`\\`、`\ ` 这类写法在
#   流水线里会静默变形；同时这份脚本需要能本地直接跑测试。
#
# 口令来源：全部在服务器侧从容器自身读取，不经过 Jenkins、不进日志、不出现在
# 命令行参数里（避免 ps 里可见）。
# =============================================================================
set -euo pipefail

TEMPLATE=${1:?用法: render-env.sh <env.template> <out.env>}
OUT=${2:?用法: render-env.sh <env.template> <out.env>}
: "${MYSQL_C:?需要 MYSQL_C（MySQL 容器名）}"
: "${REDIS_C:?需要 REDIS_C（Redis 容器名）}"
APP_ENV=${APP_ENV:-prod}
# 演示模式：true/false。模板里的 DEMO_ENABLE 行以占位方式处理，见下。
DEMO_ENABLE=${DEMO_ENABLE:-}

[ -f "$TEMPLATE" ] || { echo "模板不存在: $TEMPLATE" >&2; exit 1; }

# ── 读取服务器现有中间件口令 ────────────────────────────────────────────────
MYSQL_PW=$(docker exec "$MYSQL_C" sh -c 'printf %s "${MYSQL_ROOT_PASSWORD-}"')
# Redis 的 requirepass 写在容器启动参数里：redis-server ... --requirepass <pw>
REDIS_PW=$(docker inspect "$REDIS_C" \
  --format '{{range .Config.Cmd}}{{println .}}{{end}}' \
  | awk '/^--requirepass$/{getline; print; exit}')
# MySQL 允许空口令（MYSQL_ALLOW_EMPTY_PASSWORD），因此空值不算错误；
# 但 Redis 没有 --requirepass 时取不到口令，说明不是我们预期的那个容器。
[ -n "$REDIS_PW" ] || { echo "读不到 Redis 口令（$REDIS_C）" >&2; exit 1; }

# ── 复用上一次的密钥 ────────────────────────────────────────────────────────
# 换了 SECRET_KEY 会把所有人踢下线，换了 DATA_ENCRYPTION_KEY 会让历史密文解不开。
# 读回来的值可能带上一轮写入时的引号，先剥掉，否则每发一次版就多套一层引号。
env_unquote() {
  case "$1" in
    \'*\') local u=${1#\'}; printf '%s' "${u%\'}" ;;
    \"*\") local u=${1#\"}; printf '%s' "${u%\"}" ;;
    *)     printf '%s' "$1" ;;
  esac
}

# ── 把任意值写成 env_file 里的字面量 ────────────────────────────────────────
# compose 解析 env_file：无引号/双引号值会展开 $（$$ → $），单引号值原样保留。
# 口令里 $ # 空格 \ 都常见，所以默认用单引号；只有值自身含单引号时才退回双引号并转义。
env_quote() {
  case "$1" in
    *"'"*)
      local v=${1//\\/\\\\}   # \  → \\
      v=${v//\"/\\\"}         # "  → \"
      v=${v//\$/\$\$}         # $  → $$
      printf '"%s"' "$v"
      ;;
    *)
      printf "'%s'" "$1"
      ;;
  esac
}

OLD_SECRET=""
OLD_DEK=""
if [ -f "$OUT" ]; then
  OLD_SECRET=$(sed -n 's/^SECRET_KEY=//p' "$OUT" | head -1)
  OLD_DEK=$(sed -n 's/^DATA_ENCRYPTION_KEY=//p' "$OUT" | head -1)
  OLD_SECRET=$(env_unquote "$OLD_SECRET")
  OLD_DEK=$(env_unquote "$OLD_DEK")
fi
SECRET_KEY=${OLD_SECRET:-$(openssl rand -hex 32)}
DATA_ENC_KEY=${OLD_DEK:-$(openssl rand -hex 32)}

# ── 渲染模板 ────────────────────────────────────────────────────────────────
umask 077
TMP_OUT=$(mktemp "${OUT}.XXXXXX")
while IFS= read -r line || [ -n "$line" ]; do
  # 占位符在等号右边（如 DATABASE_PASSWORD=__MYSQL_ROOT_PASSWORD__），
  # 注释里也会出现 __XXX__ 字样，所以按「=占位符」精确匹配整行。
  case "$line" in
    "DATABASE_PASSWORD=__MYSQL_ROOT_PASSWORD__")
      printf 'DATABASE_PASSWORD=%s\n'   "$(env_quote "$MYSQL_PW")"   >> "$TMP_OUT" ;;
    "REDIS_PASSWORD=__REDIS_PASSWORD__")
      printf 'REDIS_PASSWORD=%s\n'      "$(env_quote "$REDIS_PW")"   >> "$TMP_OUT" ;;
    "SECRET_KEY=__SECRET_KEY__")
      printf 'SECRET_KEY=%s\n'          "$(env_quote "$SECRET_KEY")" >> "$TMP_OUT" ;;
    "DATA_ENCRYPTION_KEY=__DATA_ENCRYPTION_KEY__")
      printf 'DATA_ENCRYPTION_KEY=%s\n' "$(env_quote "$DATA_ENC_KEY")" >> "$TMP_OUT" ;;
    "ENVIRONMENT="*)
      printf 'ENVIRONMENT=%s\n'         "$APP_ENV"                  >> "$TMP_OUT" ;;
    "DEMO_ENABLE="*)
      # 流水线参数优先；未传则保留模板里的值（方便本地手工渲染）
      printf 'DEMO_ENABLE=%s\n'         "${DEMO_ENABLE:-${line#DEMO_ENABLE=}}" >> "$TMP_OUT" ;;
    *)
      printf '%s\n' "$line"                                        >> "$TMP_OUT" ;;
  esac
done < "$TEMPLATE"
mv "$TMP_OUT" "$OUT"
chmod 600 "$OUT"

# ── 自检：模板里的占位符必须全部消掉（只看赋值行，注释里允许出现示例名）────
if grep -qE '^[A-Z_]+=__[A-Z_]+__$' "$OUT"; then
  echo "模板里仍有未替换的占位符：" >&2
  grep -nE '^[A-Z_]+=__[A-Z_]+__$' "$OUT" >&2
  exit 1
fi
[ "$(env_unquote "$(sed -n 's/^SECRET_KEY=//p' "$OUT" | head -1)")" = "$SECRET_KEY" ] \
  || { echo "SECRET_KEY 回读不一致" >&2; exit 1; }

echo ".env 已写入 $OUT（600），口令未打印"
