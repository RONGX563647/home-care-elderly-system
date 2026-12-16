"""真实 MySQL 集成测试 —— 默认跳过，``ELDERCARE_MYSQL=1`` 时执行。

与结构测试的分工
================
SQLite 上能验证「ORM 映射自洽、Service 编排正确」，但验证不了本域几件
只有 MySQL 才有的东西：

1. ``sql/01_schema.sql`` 的真实 DDL（``CHECK`` 约束、``RANGE COLUMNS`` 分区、
   命名外键）能不能加载；
2. ``sql/02_test_data.sql`` 的 3000+ 行数据能否在带约束的真库里落地；
3. ``03_verify.sql`` 的 42 条勾稽不变量是否全部成立；
4. 分区裁剪是否真的生效（``EXPLAIN`` 的 ``partitions`` 列）。

运行方式::

    docker run -d --name ylms-mysql-test -e MYSQL_ALLOW_EMPTY_PASSWORD=yes \\
        -p 13306:3306 mysql:8.0
    set ELDERCARE_MYSQL=1
    set ELDERCARE_MYSQL_URL=mysql+aiomysql://root@127.0.0.1:13306/ylms
    pytest tests/eldercare/test_data_integrity_mysql.py -q

连接串只用于判定「有没有真库可用」，实际执行 SQL 走 ``pymysql`` 的同步连接 ——
DDL 与多语句脚本用同步游标更直接，也不必为集成测试再引一个异步驱动。
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import urlparse

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("ELDERCARE_MYSQL") != "1",
    reason="需要真实 MySQL：设置 ELDERCARE_MYSQL=1 与 ELDERCARE_MYSQL_URL",
)

BACKEND = Path(__file__).resolve().parent.parent


def _find_sql_dir() -> Path:
    """向上找带 ``01_schema.sql`` 的 ``sql/`` 目录。

    测试文件的层级会随目录调整而变，写死 ``parents[n]`` 一挪就断；
    向上探测则只在真的找不到时失败，报错信息也更明确。
    """
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "sql"
        if (candidate / "01_schema.sql").is_file():
            return candidate
    raise AssertionError(f"从 {__file__} 向上未找到 sql/01_schema.sql")


SQL_DIR = _find_sql_dir()


# ── 夹具 ──────────────────────────────────────────────────────────


def _dsn() -> dict:
    url = os.getenv("ELDERCARE_MYSQL_URL", "")
    if not url:
        pytest.skip("未设置 ELDERCARE_MYSQL_URL")
    parsed = urlparse(url.replace("mysql+aiomysql://", "mysql://").replace("mysql+asyncmy://", "mysql://"))
    return {
        "host": parsed.hostname or "127.0.0.1",
        "port": parsed.port or 3306,
        "user": parsed.username or "root",
        "password": parsed.password or "",
        "database": (parsed.path or "/ylms").lstrip("/"),
    }


@pytest.fixture(scope="module")
def sql_dir() -> Path:
    assert SQL_DIR.is_dir(), f"找不到 SQL 目录：{SQL_DIR}"
    return SQL_DIR


@pytest.fixture(scope="module")
def conn(sql_dir: Path):
    """建库 → 灌 DDL → 灌测试数据，模块内复用同一个连接。

    先 ``DROP DATABASE`` 保证每次从零开始：集成测试的价值就在于「从空库能不能
    一路走到全绿」，残留的旧表会掩盖顺序依赖导致的错误。
    """
    pymysql = pytest.importorskip("pymysql", reason="需要 pymysql：pip install pymysql")
    dsn = _dsn()

    admin = pymysql.connect(
        host=dsn["host"], port=dsn["port"], user=dsn["user"], password=dsn["password"],
        charset="utf8mb4", autocommit=True,
    )
    with admin.cursor() as cur:
        cur.execute(f"DROP DATABASE IF EXISTS `{dsn['database']}`")
        cur.execute(
            f"CREATE DATABASE `{dsn['database']}` DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_general_ci"
        )
    admin.close()

    connection = pymysql.connect(
        host=dsn["host"], port=dsn["port"], user=dsn["user"], password=dsn["password"],
        database=dsn["database"], charset="utf8mb4", autocommit=True,
        # DDL 脚本是一整个 .sql 文件，必须开多语句才能一次 execute，
        # 否则驱动会把第二条及以后的语句当成第一条的语法延续而报 1064。
        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS,
    )

    for name in ("01_schema.sql", "02_test_data.sql"):
        script = (sql_dir / name).read_text(encoding="utf-8")
        with connection.cursor() as cur:
            cur.execute(script)
            # MULTI_STATEMENTS 会产生多个结果集，不排空会让下一条 execute 报
            # "Commands out of sync"
            while cur.nextset():
                pass

    yield connection
    connection.close()


def _scalar(connection, sql: str):
    with connection.cursor() as cur:
        cur.execute(sql)
        return cur.fetchone()[0]


# ── DDL 与数据加载 ────────────────────────────────────────────────


def test_schema_creates_21_tables(conn) -> None:
    n = _scalar(conn, """
        SELECT COUNT(*) FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME LIKE 't\\_%'
    """)
    assert n == 21


def test_all_tables_use_innodb_and_utf8mb4(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT TABLE_NAME, ENGINE, TABLE_COLLATION FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME LIKE 't\\_%'
              AND (ENGINE <> 'InnoDB' OR TABLE_COLLATION NOT LIKE 'utf8mb4%')
        """)
        bad = cur.fetchall()
    assert not bad, f"引擎或字符集不合规：{bad}"


def test_every_table_has_autoincrement_bigint_id(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT t.TABLE_NAME
            FROM information_schema.TABLES t
            JOIN information_schema.COLUMNS c
              ON c.TABLE_SCHEMA = t.TABLE_SCHEMA AND c.TABLE_NAME = t.TABLE_NAME
             AND c.COLUMN_NAME = 'id'
            WHERE t.TABLE_SCHEMA = DATABASE() AND t.TABLE_NAME LIKE 't\\_%'
              AND NOT (c.COLUMN_TYPE = 'bigint' AND c.EXTRA LIKE '%auto_increment%')
        """)
        bad = [r[0] for r in cur.fetchall()]
    assert not bad, f"以下表的 id 不是 BIGINT AUTO_INCREMENT：{bad}"


def test_soft_delete_columns_but_no_deleted_id(conn) -> None:
    """本域软删除只需三列；出现 ``deleted_id`` 说明框架样板被误抄。"""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT TABLE_NAME, COLUMN_NAME FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME LIKE 't\\_%'
              AND COLUMN_NAME IN ('is_deleted', 'deleted_time', 'deleted_id')
        """)
        found: dict[str, set[str]] = {}
        for table, column in cur.fetchall():
            found.setdefault(table, set()).add(column)
    for table, columns in found.items():
        assert {"is_deleted", "deleted_time"} <= columns, f"{table} 缺少软删除列"
        assert "deleted_id" not in columns, f"{table} 不该有 deleted_id"


def test_partitioned_tables_are_pruned(conn) -> None:
    """``t_order_log`` / ``t_device_event`` 应只声明 ``event_time`` 的月分区。"""
    for table in ("t_order_log", "t_device_event"):
        with conn.cursor() as cur:
            cur.execute("""
                SELECT PARTITION_NAME, PARTITION_METHOD
                FROM information_schema.PARTITIONS
                WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s
            """, (table,))
            rows = cur.fetchall()
        assert rows, f"{table} 没有分区"
        assert all(m == "RANGE COLUMNS" for _n, m in rows), f"{table} 分区方式不是 RANGE COLUMNS"
        names = {n for n, _m in rows}
        assert "pmax" in names, f"{table} 缺少 pmax 兜底分区"
        assert len(names) >= 7, f"{table} 预建分区不足：{sorted(names)}"


def test_partition_pruning_via_explain(conn) -> None:
    """EXPLAIN 的 ``partitions`` 列只应列出命中的分区。"""
    with conn.cursor() as cur:
        cur.execute("""
            EXPLAIN SELECT COUNT(*) FROM t_order_log
            WHERE event_time >= '2026-01-01' AND event_time < '2026-02-01'
        """)
        columns = [d[0].lower() for d in cur.description]
        row = cur.fetchone()
    partitions = row[columns.index("partitions")]
    assert partitions is not None
    assert set(partitions.split(",")) == {"p202601"}, f"分区裁剪失效，实际扫描 {partitions}"


def test_check_constraints_reject_bad_data(conn) -> None:
    """CHECK 约束若被 MySQL 静默忽略，脏数据就能写进去 —— 这里实打实地试一次。

    断言到具体错误号（3819 = CHECK constraint is violated），而不是「抛了
    任何异常就算过」：语法写错、连接断开同样会抛异常，那样这条测试就永远绿。
    """
    pymysql = pytest.importorskip("pymysql", reason="需要 pymysql：pip install pymysql")
    with conn.cursor() as cur:
        with pytest.raises(pymysql.err.MySQLError) as excinfo:
            cur.execute("""
                INSERT INTO t_elder (elder_id, name, gender, birth_date, id_card, ability_level,
                                     subsidy_type, living_arrange, main_supporter, service_status,
                                     is_deleted, created_time, updated_time)
                VALUES ('999999999999', '非法性别', 'X', '1900-01-01', '999999190001010000',
                        1, 0, 0, 0, 1, 0, NOW(3), NOW(3))
            """)
    assert excinfo.value.args[0] == 3819, f"期望 CHECK 约束报错(3819)，实际 {excinfo.value}"


# ── 数据量与勾稽 ──────────────────────────────────────────────────


def test_test_data_row_counts(conn) -> None:
    """``02_test_data.sql`` 的行数基线 —— 改动生成器后这里会先报警。

    期望值与 ``sql/gen_test_data.py`` 的输出严格一致（每次生成都会在文件头
    写一行「``-- t_xxx：N 行``」），共 3688 行。

    其中 ``t_elder`` / ``t_family`` / ``t_address`` / ``t_assessment`` 比最初
    的 160 / 214 / 160 / 140 多出一批：``gen_test_data.py`` 的「2b. 补充批次」
    追加了 100 位新入册老人（各带 1 行住址、1 位家属、1 次首次评估），
    使老人主档达到 260 位。
    """
    expected = {
        "t_community": 54, "t_elder": 260, "t_family": 314, "t_address": 260,
        "t_assessment": 240, "t_device": 120, "t_device_event": 150, "t_alert": 90,
        "t_provider": 24, "t_caregiver": 90, "t_service_item": 12, "t_price_rule": 72,
        "t_order": 220, "t_order_log": 1116, "t_bill": 154, "t_payment": 110,
        "t_subsidy": 154, "t_complaint": 60, "t_visit": 100, "t_credit": 48,
        "t_supervision": 40,
    }
    actual = {t: _scalar(conn, f"SELECT COUNT(*) FROM `{t}`") for t in expected}
    assert actual == expected
    assert sum(actual.values()) == 3688
    assert sum(actual.values()) >= 500, "测试数据总量应超过 500 行"


def _run_verify_checks(conn, sql_dir: Path) -> dict[str, int]:
    """执行 ``03_verify.sql``，把 V01—V42 的 returned_rows 收成字典。"""
    script = (sql_dir / "03_verify.sql").read_text(encoding="utf-8")

    # 脚本里的 EXPLAIN 与行数统计不属于勾稽项，单独切掉，只跑 V 开头的 SELECT
    body = script.split("-- 分区裁剪验证")[0]
    checks: dict[str, int] = {}
    with conn.cursor() as cur:
        # 逐条语句执行：mysql 驱动默认不允许一次 execute 多条带结果的语句
        for stmt in _split_sql(body):
            cur.execute(stmt)
            rows = cur.fetchall()
            if not rows or len(rows[0]) != 2:
                continue
            for label, count in rows:
                m = re.match(r"^(V\d+)\s", str(label))
                if m:
                    checks[m.group(1)] = int(count)
    return checks


def _split_sql(text: str) -> list[str]:
    """按分号切分，跳过注释与空语句。"""
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("--")]
    parts = [s.strip() for s in "\n".join(lines).split(";")]
    return [s for s in parts if s and not s.upper().startswith("SET NAMES")]


def test_all_verify_checks_pass(conn, sql_dir: Path) -> None:
    checks = _run_verify_checks(conn, sql_dir)
    assert len(checks) == 42, f"应执行 42 条检查，实际 {len(checks)}：{sorted(checks)}"
    failed = {k: v for k, v in checks.items() if v != 0}
    assert not failed, f"以下勾稽检查未通过：{failed}"


def _unique_keys(conn, table: str) -> dict[str, list[str]]:
    """``{索引名: [列名, ...]}``，只取唯一索引（含 PRIMARY）。"""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT INDEX_NAME, COLUMN_NAME FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND NON_UNIQUE = 0
            ORDER BY INDEX_NAME, SEQ_IN_INDEX
            """,
            (table,),
        )
        keys: dict[str, list[str]] = {}
        for index, column in cur.fetchall():
            keys.setdefault(index, []).append(column)
        return keys


def test_business_code_uniqueness(conn) -> None:
    """业务码在真库上确实由唯一索引兜底，不依赖应用层查重。

    断言到错误号 1062 **且**报错里带着我们故意重复的那个值，而不是
    「抛了任何异常就算过」——表名拼错、缺列同样会抛异常，那样测试形同虚设。

    插法上踩过两个坑，都记在这里：

    1. 不能写成 ``INSERT INTO t (col) SELECT col FROM t LIMIT 1``。它依赖
       非严格模式给其余 NOT NULL 列填隐式默认值，而 MySQL 8 默认
       ``STRICT_TRANS_TABLES``，会先报 1364 ``Field '...' doesn't have a
       default value``，根本走不到唯一索引。这条测试原先用
       ``pytest.raises(Exception)``，于是把这个 1364 当成了「唯一索引生效」。
    2. 也不能整行复制。``t_elder`` 同时有 ``uk_elder_id`` 与
       ``uk_elder_id_card``，复制第二行时它的 ``elder_id`` 已存在，会先撞上
       另一条索引 —— 于是「id_card 被拦住」的断言其实是别的索引拦的。

    所以这里是：``CREATE TEMPORARY TABLE ... LIKE`` 复制出同名临时表（索引
    跟着复制、外键不带），再把临时表里「除被测索引外」的唯一索引全部删掉，
    这样 1062 只可能来自被测的那一条。
    """
    pymysql = pytest.importorskip("pymysql", reason="需要 pymysql：pip install pymysql")
    for table, column in [
        ("t_community", "community_id"),
        ("t_elder", "elder_id"),
        ("t_elder", "id_card"),
        ("t_device", "device_id"),
        ("t_order", "order_id"),
        ("t_bill", "bill_id"),
    ]:
        indexes = _unique_keys(conn, table)
        target = [name for name, cols in indexes.items() if cols == [column]]
        assert target, f"{table} 没有以 {column} 单列构成的唯一索引：{indexes}"
        target_index = target[0]

        with conn.cursor() as cur:
            cur.execute(f"SELECT `{column}` FROM `{table}` LIMIT 1")
            row = cur.fetchone()
        assert row is not None, f"{table} 没有数据，无法验证唯一索引"
        dup = row[0]

        tmp = f"_tmp_uk_{table}"
        with conn.cursor() as cur:
            cur.execute(f"DROP TEMPORARY TABLE IF EXISTS `{tmp}`")
            cur.execute(f"CREATE TEMPORARY TABLE `{tmp}` LIKE `{table}`")
            cur.execute(
                """
                SELECT COLUMN_NAME FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME <> 'id'
                ORDER BY ORDINAL_POSITION
                """,
                (table,),
            )
            cols = [r[0] for r in cur.fetchall()]
            # 只保留被测的唯一索引，其余唯一索引全删，让 1062 的责任唯一。
            # PRIMARY 不动：``id`` 是自增列且不参与复制，两行会拿到不同 id，
            # 不会撞主键；何况 auto_increment 列必须留在某个键里，删掉主键
            # MySQL 会直接拒绝（1075）。
            for name in indexes:
                if name not in (target_index, "PRIMARY"):
                    cur.execute(f"ALTER TABLE `{tmp}` DROP INDEX `{name}`")

            col_list = ", ".join(f"`{c}`" for c in cols)
            select_list = ", ".join("%s" if c == column else f"`{c}`" for c in cols)
            # 先灌一行原样数据，再灌一行「只有目标列重复」的数据。
            cur.execute(f"INSERT INTO `{tmp}` ({col_list}) SELECT {col_list} FROM `{table}` LIMIT 1")
            with pytest.raises(pymysql.err.IntegrityError) as excinfo:
                cur.execute(
                    f"INSERT INTO `{tmp}` ({col_list}) SELECT {select_list} FROM `{table}` LIMIT 1 OFFSET 1",
                    (dup,),
                )
            cur.execute(f"DROP TEMPORARY TABLE IF EXISTS `{tmp}`")

        assert excinfo.value.args[0] == 1062, f"{table}.{column} 未被唯一索引拦住：{excinfo.value}"
        assert f"'{dup}'" in str(excinfo.value), (
            f"{table}.{column} 报的不是我们撞的那个值（{dup!r}）：{excinfo.value}"
        )


def test_money_columns_are_integer_cents(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND (COLUMN_NAME LIKE '%amount%' OR COLUMN_NAME LIKE '%amt%' OR COLUMN_NAME LIKE '%price%')
        """)
        bad = [(t, c, d) for t, c, d in cur.fetchall() if d not in ("int", "bigint")]
    assert not bad, f"金额列必须是整数（分）：{bad}"
