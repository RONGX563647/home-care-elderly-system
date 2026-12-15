#!/usr/bin/env bash
# =============================================================================
# 把 eldercare 的 DDL 与种子数据同步进 Docker 初始化目录。
#
# 为什么需要这一步
# ================
# `docker/docker-compose.yaml` 把 `./mysql/init` 挂成 MySQL 官方镜像的
# `/docker-entrypoint-initdb.d`，容器**首次**启动时会按文件名顺序执行里面的
# `.sql` / `.sh`。但 eldercare 的建表脚本放在仓库根的 `sql/` 下（那是数据库
# 设计文档的交付物，同时被 `tests/eldercare` 的 MySQL 集成测试直接读取），
# 并不在初始化目录里 —— 不拷过去，空库启动后应用只能靠 ORM `create_all`
# 兜底：表能建出来，但 CHECK 约束、分区、命名外键这些 DDL 里才有的东西
# 全部丢失，`sql/03_verify.sql` 的 42 条勾稽也就无从谈起。
#
# 为什么不直接复制文件进仓库
# ==========================
# 复制会产生两份内容相同、迟早不一致的 DDL。这里在部署时拷一次，并在文件
# 头部写明来源与「勿手改」提示；`--check` 可以校验副本是否已过期，适合放进
# CI 或部署前检查。
#
# 用法
# ====
#   ./scripts/sync-sql-to-docker.sh          # 拷贝到 docker/mysql/init/
#   ./scripts/sync-sql-to-docker.sh --check  # 只校验，过期时返回码 1
# =============================================================================
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dst_dir="$root/docker/mysql/init"

# 数据库交付物在仓库根的 sql/ 下（`src/FastapiAdmin` 的直接父级不是仓库根，
# 两者的相对层级在历史上有过调整），所以向上探测带 `01_schema.sql` 的目录，
# 与 tests/eldercare/test_data_integrity_mysql.py 的 `_find_sql_dir` 同一口径。
src_dir=""
probe="$root"
while [[ "$probe" != "$(dirname "$probe")" ]]; do
    if [[ -f "$probe/sql/01_schema.sql" ]]; then
        src_dir="$probe/sql"
        break
    fi
    probe="$(dirname "$probe")"
done
if [[ -z "$src_dir" ]]; then
    echo "✗ 从 $root 向上未找到 sql/01_schema.sql" >&2
    exit 1
fi

# 03_verify.sql 是校验脚本，不是初始化脚本：入口目录里放着一份「期望返回 0」
# 的检查会在每次首启时执行一遍却不影响结果，只会让人误以为初始化失败。
files=("01_schema.sql" "02_test_data.sql")

mode="copy"
if [[ "${1:-}" == "--check" ]]; then
    mode="check"
fi

header() {
    cat <<EOF
-- ⚠️ 本文件由 scripts/sync-sql-to-docker.sh 从仓库根 $1 生成，请勿手改。
-- 源文件：$1（数据库设计交付物，同时被 tests/eldercare 的真库测试读取）
-- 重新生成：./scripts/sync-sql-to-docker.sh
EOF
}

failed=0
for name in "${files[@]}"; do
    src="$src_dir/$name"
    dst="$dst_dir/$name"
    if [[ ! -f "$src" ]]; then
        echo "✗ 找不到源文件：$src" >&2
        exit 1
    fi
    tmp="$(mktemp)"
    { header "$(basename "$src_dir")/$name"; cat "$src"; } >"$tmp"

    if [[ "$mode" == "check" ]]; then
        if [[ ! -f "$dst" ]] || ! cmp -s "$tmp" "$dst"; then
            echo "✗ $name 与 sql/$name 不一致，请重新运行 ./scripts/sync-sql-to-docker.sh" >&2
            failed=1
        fi
    else
        cp "$tmp" "$dst"
        echo "✓ $name → docker/mysql/init/$name"
    fi
    rm -f "$tmp"
done

if [[ "$mode" == "check" ]]; then
    if [[ "$failed" -eq 0 ]]; then
        echo "✓ docker/mysql/init/ 与 sql/ 一致"
    fi
    exit "$failed"
fi

echo "完成。全新数据卷首次启动 MySQL 时会自动执行这些脚本。"
