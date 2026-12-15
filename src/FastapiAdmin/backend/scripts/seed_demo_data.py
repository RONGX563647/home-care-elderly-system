#!/usr/bin/env python
"""把仓库根目录的 ``sql/02_test_data.sql`` 导入 SQLite 演示库。

为什么需要这个脚本
==================
``sql/02_test_data.sql`` 是按 MySQL 8.0 生成的（``SET FOREIGN_KEY_CHECKS``、
反引号、``/*! ... */`` 可执行注释、UTF-8 中文字面量），SQLite 无法直接执行。
而 ORM 自举（``app/scripts/initialize.py`` 的 ``create_tables()``）只建表、不灌数，
于是「真后端 + 演示数据」这条链路缺了最后一环 —— 本脚本补上它。

它做什么
========
1. **不依赖 ORM / FastAPI 运行时**：只连 SQLite 文件，用标准库 ``sqlite3`` 写入，
   这样可以在服务未启动时反复执行，也不会因为导入 app 而触发环境/Redis 初始化。
2. **只处理 INSERT**：``02_test_data.sql`` 只含 21 条 ``INSERT INTO ... VALUES``
   批量语句与少量 ``SET`` / 文件末尾的 ``SELECT ... UNION ALL`` 核对语句。
   前者逐条翻译，后者（核对查询）原样跳过；解析器只在字符串外识别分号，因此
   中文字面量里的标点不会把语句切碎。
3. **翻译规则**（逐条、可审计，不做全局正则替换）：
   - 去掉字符串外的 ``/*! ... */`` 可执行注释与 ``--`` 行注释；
   - 去掉 ``SET NAMES`` / ``SET FOREIGN_KEY_CHECKS``；
   - ``INSERT INTO`` → ``INSERT OR IGNORE INTO``（业务码唯一键冲突时跳过而非报错，
     脚本可重复执行而不会产生重复行）；
   - 表名与列名的反引号保留 —— SQLite 完全接受 `` `col` ``；
   - 字面量原样保留：数据文件里没有反斜杠转义、没有 ``NOW()``、没有 ``DEFAULT``，
     所以不需要把 MySQL 字符串语法改写为 SQLite。**金额列保持整数（分）**。
4. **补 ORM 默认列**：SQL 里没有 ``id`` 列，交给 SQLite 自增；
   ``is_deleted`` 由 ORM 建表为 ``NOT NULL`` 且**无表级默认值**，而 MySQL 脚本
   多数表不写这一列 —— 脚本会显式补 ``0``（与 ORM 的 ``default=False`` 一致）。
   其余列（``created_time`` / ``updated_time`` / ``deleted_time``）SQL 已显式给出。
5. **应用后做两项校验**：按表统计行数；检查每条 INSERT 实际写入行数与 VALUES
   元组数是否一致（不一致即说明有唯一键冲突被 ``OR IGNORE`` 跳过，需要人工确认）。

用法::

    # 1) 让后端在目标库上建表并初始化框架数据（会启动 Redis/调度器）：
    #    后台起一份，等日志出现「Application startup complete」再停掉。
    ENVIRONMENT=dev DATABASE_NAME=ylms_demo SERVER_PORT=8013 DEBUG=False \
        python -m uvicorn app:create_app --factory --host 127.0.0.1 --port 8013

    # 2) 导入演示业务数据（重复执行请加 --reset）
    python scripts/seed_demo_data.py --db ylms_demo.db --reset

    # 只灌核心四表（排查用）
    python scripts/seed_demo_data.py --db ylms_demo.db --only t_community,t_elder,t_provider,t_service_item

参数:
- ``--db``: SQLite 文件路径；相对路径按**当前工作目录**解释（即 backend/）。
- ``--sql``: 数据 SQL 路径；默认按脚本位置向上找到仓库根的 ``sql/02_test_data.sql``。
- ``--only``: 逗号分隔的表名白名单，缺省导入全部。
- ``--reset``: 先清空涉表再导入；``t_visit`` / ``t_supervision`` 没有唯一业务键，
  不加它会重复累加。
- ``--dry-run``: 只解析并打印将执行的语句数与各表行数，不写库。
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from pathlib import Path

# 脚本位于 backend/scripts/，仓库根在 src/FastapiAdmin 之上；
# 逐层向上找 ``sql/02_test_data.sql``，避免把目录层级写死。
_SCRIPT_DIR = Path(__file__).resolve().parent


def _find_default_sql() -> Path:
    for parent in _SCRIPT_DIR.parents:
        candidate = parent / "sql" / "02_test_data.sql"
        if candidate.is_file():
            return candidate
    return _SCRIPT_DIR.parents[-1] / "sql" / "02_test_data.sql"


_DEFAULT_SQL = _find_default_sql()

#: 允许的 INSERT 语句头：`INSERT INTO `t_xxx` (...) VALUES`
_INSERT_HEAD = re.compile(r"^INSERT\s+INTO\s+`?(\w+)`?\s*\((.*?)\)\s*VALUES\s*", re.IGNORECASE | re.DOTALL)
_BACKTICK = re.compile(r"`")


@dataclass
class InsertStatement:
    """一条已解析的 INSERT。"""

    table: str
    columns: list[str]
    values_sql: str
    tuples: int
    raw: str = ""


@dataclass
class SeedReport:
    """导入结果汇总。"""

    counts: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def strip_comments(text: str) -> str:
    """去掉字符串外的 SQL 注释，保留中文与字符串内标点。

    只处理 ``--`` 行注释与 ``/*! ... */`` / ``/* ... */`` 块注释。
    ``02_test_data.sql`` 没有 ``#`` 注释，也不存在字符串内含 ``--`` 的情况
    （``gen_test_data.py`` 生成的中文里只有逗号、顿号、括号）。
    """
    out: list[str] = []
    i, n = 0, len(text)
    in_str: str | None = None
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == in_str:
                # SQL 标准的 '' 转义：连续两个引号视为一个转义字符，仍在字符串内
                if i + 1 < n and text[i + 1] == in_str:
                    out.append(text[i + 1])
                    i += 2
                    continue
                in_str = None
            elif ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            i += 1
            continue
        if ch in ("'", '"'):
            in_str = ch
            out.append(ch)
            i += 1
            continue
        if ch == "-" and text.startswith("--", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def split_statements(text: str) -> list[str]:
    """按字符串外的分号切分语句。"""
    statements: list[str] = []
    buf: list[str] = []
    in_str: str | None = None
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if in_str:
            buf.append(ch)
            if ch == in_str:
                if i + 1 < n and text[i + 1] == in_str:
                    buf.append(text[i + 1])
                    i += 2
                    continue
                in_str = None
            elif ch == "\\" and i + 1 < n:
                buf.append(text[i + 1])
                i += 2
                continue
        elif ch in ("'", '"'):
            in_str = ch
            buf.append(ch)
        elif ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def count_tuples(values_sql: str) -> int:
    """数字符串外、括号深度为 1 处的逗号 +1，得到 VALUES 元组个数。"""
    depth = 0
    in_str: str | None = None
    tuples = 0
    i, n = 0, len(values_sql)
    seen_any = False
    while i < n:
        ch = values_sql[i]
        if in_str:
            if ch == in_str:
                if i + 1 < n and values_sql[i + 1] == in_str:
                    i += 2
                    continue
                in_str = None
            elif ch == "\\" and i + 1 < n:
                i += 2
                continue
        elif ch in ("'", '"'):
            in_str = ch
        elif ch == "(":
            depth += 1
            if depth == 1:
                tuples += 1
                seen_any = True
        elif ch == ")":
            depth -= 1
        i += 1
    if not seen_any:
        raise ValueError("VALUES 段里没有找到任何元组")
    return tuples


def parse_inserts(sql_text: str) -> tuple[list[InsertStatement], list[str]]:
    """解析出全部 INSERT；返回 (语句列表, 被跳过的语句头)。

    被跳过的语句通常是 ``SET ...`` 与文件末尾的核对查询（``SELECT ... UNION ALL``）。
    解析器不认识任何其它 ``INSERT`` 形态：若出现 ``INSERT ... SELECT`` 会抛错，
    因为该形态的翻译语义与 ``INSERT OR IGNORE ... VALUES`` 不可比，宁可失败也不静默丢数。
    """
    cleaned = strip_comments(sql_text)
    inserts: list[InsertStatement] = []
    skipped: list[str] = []
    for stmt in split_statements(cleaned):
        head = stmt[:80].replace("\n", " ")
        match = _INSERT_HEAD.match(stmt)
        if not match:
            skipped.append(head)
            continue
        table = match.group(1)
        columns = [column.strip().strip("`").strip() for column in match.group(2).split(",")]
        values_sql = stmt[match.end() :].strip()
        if not values_sql.startswith("("):
            raise ValueError(f"表 {table} 的 INSERT 不是 VALUES 形态，脚本不做翻译：{head}")
        tuples = count_tuples(values_sql)
        inserts.append(InsertStatement(table=table, columns=columns, values_sql=values_sql, tuples=tuples, raw=stmt))
    return inserts, skipped


def to_sqlite_insert(statement: InsertStatement, fill: dict[str, str] | None = None, ignore_conflicts: bool = True) -> str:
    """把一条 MySQL INSERT 翻译为 SQLite INSERT。

    表名/列名反引号原样保留（SQLite 支持）；只改语句头、冲突策略，并在必要时
    追加 SQL 未覆盖的 NOT NULL 列（见 ``_COLUMN_FILL_DEFAULTS``）。
    字符串字面量与数字（含金额「分」的整数）原样透传，不做任何类型转换 ——
    任何隐式转换都可能把 ``1800`` 变成 ``'1800'`` 并破坏后续 SUM/比较。
    """
    columns = list(statement.columns)
    fill = fill or {}
    extra_columns = [name for name in fill if name not in columns]
    if extra_columns:
        columns_sql = ", ".join([f"`{column}`" for column in columns] + [f"`{name}`" for name in extra_columns])
        values_sql = _append_values(statement.values_sql, [fill[name] for name in extra_columns], statement.tuples)
    else:
        columns_sql = ", ".join(f"`{column}`" for column in columns)
        values_sql = statement.values_sql
    verb = "INSERT OR IGNORE INTO" if ignore_conflicts else "INSERT INTO"
    return f"{verb} `{statement.table}` ({columns_sql}) VALUES {values_sql}"


def _append_values(values_sql: str, extra: list[str], tuples: int) -> str:
    """在 VALUES 的每个元组末尾追加常量（字符串外的 ``)`` 处插入）。

    这个方法刻意不做正则整段替换：``VALUES`` 段里可能含带括号的中文/JSON
    字面量，只有「括号深度归零的那个 ``)``」才是元组结束。
    """
    suffix = ", " + ", ".join(extra)
    out: list[str] = []
    depth = 0
    in_str: str | None = None
    i, n = 0, len(values_sql)
    seen = 0
    while i < n:
        ch = values_sql[i]
        if in_str:
            out.append(ch)
            if ch == in_str:
                if i + 1 < n and values_sql[i + 1] == in_str:
                    out.append(values_sql[i + 1])
                    i += 2
                    continue
                in_str = None
            elif ch == "\\" and i + 1 < n:
                out.append(values_sql[i + 1])
                i += 2
                continue
        elif ch in ("'", '"'):
            in_str = ch
            out.append(ch)
        elif ch == "(":
            depth += 1
            out.append(ch)
        elif ch == ")":
            depth -= 1
            if depth == 0:
                out.append(suffix)
                seen += 1
            out.append(ch)
        else:
            out.append(ch)
        i += 1
    if seen != tuples:
        raise ValueError(f"补齐列时元组数不一致：期望 {tuples}，实际 {seen}")
    return "".join(out)


def table_exists(conn: sqlite3.Connection, schema: str, table: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone() is not None


#: ORM 建表时 ``is_deleted`` 是 ``BOOLEAN NOT NULL`` 但**没有服务端默认值**
#: （默认值由 SQLAlchemy 在 Python 侧提供，DDL 里不落库）。MySQL 脚本大多数
#: 表的 INSERT 不写这一列 —— 若原样搬到 SQLite，``INSERT OR IGNORE`` 会因
#: NOT NULL 约束逐行静默丢弃。这里显式补 0，与 ORM 的 ``default=False`` 一致。
_COLUMN_FILL_DEFAULTS: dict[str, str] = {"is_deleted": "0"}


def missing_required_columns(conn: sqlite3.Connection, table: str, provided: list[str]) -> list[str]:
    """找出 INSERT 未覆盖、且 NOT NULL 又没有表级默认值的列（``id`` 自增除外）。"""
    info = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
    provided_set = set(provided)
    return [
        # PRAGMA table_info: (cid, name, type, notnull, dflt_value, pk)
        row[1]
        for row in info
        if row[3] == 1 and row[4] is None and row[5] == 0 and row[1] not in provided_set
    ]


def seed(db_path: Path, sql_path: Path, only: set[str] | None, dry_run: bool, reset: bool = False) -> SeedReport:
    """执行导入并返回统计。"""
    if not db_path.exists():
        raise SystemExit(f"数据库文件不存在：{db_path}（请先用后端 create_tables() 建表）")
    if not sql_path.exists():
        raise SystemExit(f"SQL 文件不存在：{sql_path}")

    inserts, skipped = parse_inserts(sql_path.read_text(encoding="utf-8"))
    report = SeedReport()

    conn = sqlite3.connect(str(db_path), timeout=30.0)
    try:
        conn.execute("PRAGMA foreign_keys = OFF")  # 与 MySQL 脚本一致：数据已按父→子顺序排列，且不建 FK 约束
        conn.execute("PRAGMA busy_timeout = 30000")
        conn.execute("PRAGMA journal_mode = WAL")
        existing = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}

        planned_tables = {statement.table for statement in inserts}
        missing = sorted(planned_tables - existing)
        if missing:
            raise SystemExit("以下表在库里不存在，请先用后端启动一次完成 create_tables()：\n  " + "\n  ".join(missing))

        if reset:
            # t_visit / t_supervision 没有唯一业务键，OR IGNORE 去不掉重复行；
            # 需要可重复导入时先清空本次涉及的 21 张表（不动 sys_* 框架表）。
            for table in sorted(planned_tables):
                if not only or table in only:
                    conn.execute(f'DELETE FROM "{table}"')
            report.warnings.append(f"已清空 {len(planned_tables if not only else only)} 张业务表后重新导入")

        # 按语句顺序（父表在前）执行；单事务提交，失败即整体回滚
        executed = 0
        for statement in inserts:
            if only and statement.table not in only:
                continue
            if statement.table not in existing:
                report.warnings.append(f"跳过 {statement.table}：表不存在")
                continue

            # 补齐表定义里 NOT NULL 但 SQL 未写的列（目前只有 is_deleted）。
            # 不补的话 SQLite 会以 NOT NULL 约束拒收，而 OR IGNORE 把拒绝变成
            # 「静默跳过」—— 这正是最容易误判成「数据重复」的失败模式。
            required = missing_required_columns(conn, statement.table, statement.columns)
            fill = {name: _COLUMN_FILL_DEFAULTS[name] for name in required if name in _COLUMN_FILL_DEFAULTS}
            unfillable = [name for name in required if name not in _COLUMN_FILL_DEFAULTS]
            if unfillable:
                report.warnings.append(f"跳过 {statement.table}：列 {unfillable} 为 NOT NULL 且无默认值，脚本不知道填什么")
                continue

            sql = to_sqlite_insert(statement, fill=fill)
            if dry_run:
                print(f"[dry-run] {statement.table}: {statement.tuples} 行\n  {sql[:160]}...")
                continue
            before = conn.total_changes
            conn.execute(sql)
            inserted = conn.total_changes - before
            if inserted != statement.tuples:
                report.warnings.append(f"{statement.table}: 期望 {statement.tuples} 行，实际写入 {inserted} 行（唯一键冲突被 OR IGNORE 跳过，请核对数据是否重复导入）")
            executed += 1

        if dry_run:
            report.warnings.append(f"dry-run：解析到 {len(inserts)} 条 INSERT，跳过 {len(skipped)} 条非 INSERT 语句")
            return report

        conn.commit()

        # 行数统计：只统计本次涉表，避免把框架 sys_* 表混进报告
        for table in sorted(planned_tables):
            if (only and table not in only) or table not in existing:
                continue
            report.counts[table] = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]

        report.warnings.append(f"已执行 {executed} 条 INSERT；跳过 {len(skipped)} 条非 INSERT 语句")
        return report
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把 sql/02_test_data.sql 导入 SQLite 演示库")
    parser.add_argument("--db", default="ylms_demo.db", help="SQLite 文件路径（默认 backend/ylms_demo.db）")
    parser.add_argument("--sql", default=str(_DEFAULT_SQL), help="数据 SQL 路径（默认仓库根 sql/02_test_data.sql）")
    parser.add_argument("--only", default="", help="逗号分隔的表名白名单，缺省全部导入")
    parser.add_argument("--reset", action="store_true", help="导入前清空涉表（t_visit 等无唯一键的表需要它才能重复导入）")
    parser.add_argument("--dry-run", action="store_true", help="只解析与打印，不写库")
    args = parser.parse_args(argv)

    only = {name.strip() for name in args.only.split(",") if name.strip()} or None
    db_path = Path(args.db).expanduser()
    sql_path = Path(args.sql).expanduser()

    report = seed(db_path, sql_path, only, args.dry_run, reset=args.reset)
    print(f"\n数据库：{db_path.resolve()}")
    print(f"数据源：{sql_path.resolve()}")
    if report.counts:
        width = max(len(name) for name in report.counts) + 2
        print("\n各表行数：")
        for table, count in report.counts.items():
            print(f"  {table:<{width}} {count:>6}")
        print(f"  {'合计':<{width}} {sum(report.counts.values()):>6}")
    for warning in report.warnings:
        print(f"⚠️  {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
