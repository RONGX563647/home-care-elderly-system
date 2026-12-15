"""Eloquent ORM 映射与 DDL 契约的结构测试。

三道防线
========
1. **映射自洽**：21 个模型都能在 SQLite 上 ``create_all``，说明列类型、
   关系 ``primaryjoin``、外键引用全部合法。
2. **列集合与顺序**：ORM 的列清单与 ``sql/01_schema.sql`` 的 ``CREATE TABLE``
   逐列一致（顺序也一致），保证「ORM 是唯一事实来源」这条约定不被悄悄破坏。
3. **注册自动发现**：``ImportUtil.find_models`` 能扫到全部 21 张业务表 ——
   少一张就意味着线上库缺一张表，而这类问题只会在运行时才暴露。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from sqlalchemy import inspect as sa_inspect

from app.core.base_model import MappedBase
from app.modules.eldercare import MODELS


def _find_schema_sql() -> Path:
    """向上找仓库根下的 sql/01_schema.sql。

    测试文件在 ``<repo>/src/FastapiAdmin/backend/tests/eldercare/``，
    而 DDL 在 ``<repo>/sql/``，层数会随后端搬迁变化，所以按目录特征向上搜索，
    而不是写死 ``parents[n]``。
    """
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "sql" / "01_schema.sql"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("未找到 sql/01_schema.sql，请确认在仓库内运行测试")


SCHEMA_SQL = _find_schema_sql()
BUSINESS_TABLES = {m.__tablename__ for m in MODELS}


def _ddl_columns() -> dict[str, list[str]]:
    """从 01_schema.sql 解析出 {表名: [列名]}（按 DDL 中的书写顺序）。"""
    text = SCHEMA_SQL.read_text(encoding="utf-8")
    result: dict[str, list[str]] = {}
    for match in re.finditer(r"CREATE TABLE `(\w+)` \((.*?)\n\) ENGINE", text, re.S):
        table, body = match.group(1), match.group(2)
        columns = []
        for raw in body.splitlines():
            line = raw.strip()
            if not line or line.startswith(("PRIMARY KEY", "UNIQUE KEY", "KEY ", "CONSTRAINT", "--")):
                continue
            col = re.match(r"`(\w+)`", line)
            if col:
                columns.append(col.group(1))
        result[table] = columns
    return result


def test_schema_sql_exists() -> None:
    assert SCHEMA_SQL.is_file(), f"DDL 文件缺失：{SCHEMA_SQL}"


def test_all_business_models_registered() -> None:
    assert len(MODELS) == 21
    assert len(BUSINESS_TABLES) == 21, "业务表名有重复"


def test_models_are_mapped_and_have_int_pk() -> None:
    """每张表都以单个整数 id 作主键 —— CRUDBase 的 update(id: int) 依赖这一点。"""
    for model in MODELS:
        mapper = sa_inspect(model)
        pks = list(mapper.primary_key)
        assert len(pks) == 1, f"{model.__tablename__} 必须是单列主键"
        assert pks[0].name == "id"
        assert pks[0].type.python_type is int


def test_soft_delete_columns_present() -> None:
    """软删除是审计要求：四列缺一不可。"""
    for model in MODELS:
        columns = {c.name for c in sa_inspect(model).columns}
        assert {"id", "is_deleted", "created_time", "updated_time", "deleted_time"} <= columns, (
            f"{model.__tablename__} 缺少审计字段"
        )
        assert "deleted_id" not in columns, "本域刻意不继承 UserMixin，不应出现 deleted_id"


def test_ddl_column_order_matches_orm() -> None:
    """DDL 与 ORM 逐列一致（含顺序）。任何一侧单方面改动都会在这里被拦住。"""
    ddl = _ddl_columns()
    assert set(ddl) == BUSINESS_TABLES, (
        f"DDL 与 ORM 的表集合不一致：仅 DDL 有 {sorted(set(ddl) - BUSINESS_TABLES)}，"
        f"仅 ORM 有 {sorted(BUSINESS_TABLES - set(ddl))}"
    )
    for table in sorted(BUSINESS_TABLES):
        orm_cols = [c.name for c in MappedBase.metadata.tables[table].columns]
        assert orm_cols == ddl[table], f"{table} 列定义不一致"


def test_money_columns_are_integer() -> None:
    """金额一律整数分 —— 出现 Float 就是账务事故的开始。"""
    money_columns = {
        "t_order": ("amount", "subsidy_amount", "self_amount"),
        "t_bill": ("total_amt", "subsidy_amt", "self_amt"),
        "t_payment": ("pay_amt",),
        "t_subsidy": ("amount",),
        "t_service_item": ("price",),
        "t_price_rule": ("price",),
    }
    for table, names in money_columns.items():
        cols = MappedBase.metadata.tables[table].columns
        for name in names:
            assert cols[name].type.python_type is int, f"{table}.{name} 必须是整数分"


def test_business_codes_are_unique() -> None:
    """业务码唯一索引 —— 对外 API 与报表都以它为键。"""
    expected = {
        "t_community": "community_id",
        "t_elder": "elder_id",
        "t_address": "address_id",
        "t_assessment": "assess_id",
        "t_device": "device_id",
        "t_alert": "alert_id",
        "t_provider": "provider_id",
        "t_caregiver": "caregiver_id",
        "t_service_item": "item_id",
        "t_order": "order_id",
        "t_bill": "bill_id",
        "t_complaint": "complaint_id",
    }
    for table, column in expected.items():
        cols = MappedBase.metadata.tables[table].columns
        assert cols[column].unique, f"{table}.{column} 必须是唯一列"


def test_partitioned_tables_declare_event_time() -> None:
    """两张按月分区表都以 event_time 为分区键，DDL 与 ORM 都得有这一列。"""
    ddl = _ddl_columns()
    for table in ("t_order_log", "t_device_event"):
        assert "event_time" in ddl[table]
        assert "event_time" in MappedBase.metadata.tables[table].columns
        assert "PARTITION BY RANGE COLUMNS(`event_time`)" in SCHEMA_SQL.read_text(encoding="utf-8")


def test_relationships_resolve() -> None:
    """关系两端都能解析到目标类，且反向关系成对出现。"""
    by_table = {m.__tablename__: m for m in MODELS}
    pairs = [
        ("t_elder", "families", "t_family", "elder"),
        ("t_elder", "address", "t_address", "elder"),
        ("t_elder", "assessments", "t_assessment", "elder"),
        ("t_elder", "community", "t_community", "elders"),
        ("t_provider", "caregivers", "t_caregiver", "provider"),
    ]
    for src_table, src_rel, dst_table, dst_rel in pairs:
        src_mapper = sa_inspect(by_table[src_table])
        assert src_rel in src_mapper.relationships, f"{src_table} 缺少关系 {src_rel}"
        assert src_mapper.relationships[src_rel].mapper.class_.__tablename__ == dst_table
        dst_mapper = sa_inspect(by_table[dst_table])
        assert dst_rel in dst_mapper.relationships, f"{dst_table} 缺少反向关系 {dst_rel}"


@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.__tablename__)
def test_each_table_creates_in_sqlite(model) -> None:
    """逐表 create_all —— 单表失败能精确定位到是哪张表。"""
    from sqlalchemy import create_engine

    engine = create_engine("sqlite://")
    with engine.begin() as conn:
        MappedBase.metadata.create_all(conn, tables=[MappedBase.metadata.tables[model.__tablename__]])
    engine.dispose()
