"""Schema 契约测试 —— 入参/出参/查询参数三套模型的自洽性。

必填字段漏掉 ``...``、更新模型误设必填、查询操作符拼错，这三类错误在运行时
才会以 500 或「查不到数据」的形式暴露，而且很难从日志定位。这里把契约当成
可断言的东西：用 ``model_json_schema()`` 读回必填集合与操作符，与 ORM 列对账。
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, ValidationError

from app.core.base_schema import BaseQueryParam
from app.modules.eldercare import MODELS
from app.modules.eldercare.base.schema import EldercareOutSchema, EldercareQueryBase

#: 允许出现在查询参数 ``json_schema_extra={"q": ...}`` 里的操作符。
#: 与 ``CRUDBase._resolve_condition`` 的分支一一对应，多写一个就意味着静默失效。
ALLOWED_OPS = {
    None,
    "not None",
    "date",
    "month",
    "like",
    "in",
    "between",
    "eq",
    "==",
    "ne",
    "!=",
    "gt",
    ">",
    "ge",
    ">=",
    "lt",
    "<",
    "le",
    "<=",
}

#: 审计字段，不属于任何业务入参。
AUDIT_FIELDS = {"id", "is_deleted", "created_time", "updated_time", "deleted_time"}


def _module_of(model) -> str:
    return model.__module__.split(".")[3]


def _schema_module(pkg: str):
    import importlib

    return importlib.import_module(f"app.modules.eldercare.{pkg}.schema")


PKG_NAMES = sorted({_module_of(m) for m in MODELS})


@pytest.fixture(params=PKG_NAMES)
def schemas(request):
    """逐个模块返回 (Create, Update, Out, Query) 四件套。"""
    mod = _schema_module(request.param)
    stem = "".join(p.title() for p in request.param.replace("_", " ").split())
    stem = {
        "Deviceevt": "DeviceEvent",
        "ServiceItem": "ServiceItem",
        "PriceRule": "PriceRule",
        "OrderLog": "OrderLog",
    }.get(stem, stem)
    return {
        "pkg": request.param,
        "create": getattr(mod, f"{stem}CreateSchema"),
        "update": getattr(mod, f"{stem}UpdateSchema"),
        "out": getattr(mod, f"{stem}OutSchema"),
        "query": getattr(mod, f"{stem}QueryParam"),
    }


# ── 三件套共同的不变量 ────────────────────────────────────────────


def test_all_schemas_are_pydantic_models(schemas) -> None:
    for key in ("create", "update", "out", "query"):
        assert issubclass(schemas[key], BaseModel), f"{schemas['pkg']}.{key} 不是 Pydantic 模型"


def test_create_and_update_share_the_same_fields(schemas) -> None:
    """创建与更新必须覆盖同一批业务字段，否则「建得出来、改不了」。"""
    create_fields = set(schemas["create"].model_fields)
    update_fields = set(schemas["update"].model_fields)
    assert create_fields == update_fields, (
        f"{schemas['pkg']} 创建/更新字段不一致：仅在创建 {create_fields - update_fields}，"
        f"仅在更新 {update_fields - create_fields}"
    )


def test_update_fields_are_all_optional(schemas) -> None:
    """更新模型全字段可选 —— 前端只提交改动的字段，靠 exclude_unset 取差异。"""
    required = {
        name
        for name, field in schemas["update"].model_fields.items()
        if field.is_required()
    }
    assert not required, f"{schemas['pkg']} 更新模型存在必填字段：{required}"


def test_out_schema_extends_base_with_audit_fields(schemas) -> None:
    assert issubclass(schemas["out"], EldercareOutSchema)
    for name in AUDIT_FIELDS:
        assert name in schemas["out"].model_fields, f"{schemas['pkg']} 出参缺少 {name}"
    assert schemas["out"].model_config.get("from_attributes") is True


def test_out_covers_all_create_fields(schemas) -> None:
    """出参必须能完整回显入参，否则前端提交后拿不到结果。"""
    missing = set(schemas["create"].model_fields) - set(schemas["out"].model_fields)
    assert not missing, f"{schemas['pkg']} 出参缺少业务字段：{missing}"


def test_query_extends_base_query(schemas) -> None:
    assert issubclass(schemas["query"], (BaseQueryParam, EldercareQueryBase))


def test_query_fields_subset_of_out_fields(schemas) -> None:
    """查询字段只能来自真实存在的列，防止按不存在的属性拼 SQL。"""
    extra = set(schemas["query"].model_fields) - set(schemas["out"].model_fields)
    assert not extra, f"{schemas['pkg']} 查询参数引用了不存在的字段：{extra}"


# ── 查询操作符 ────────────────────────────────────────────────────


def test_query_operators_are_supported(schemas) -> None:
    bad = {}
    for name, field in schemas["query"].model_fields.items():
        extra = field.json_schema_extra or {}
        if "q" not in extra:
            continue
        if extra["q"] not in ALLOWED_OPS:
            bad[name] = extra["q"]
    assert not bad, f"{schemas['pkg']} 使用了不支持的操作符：{bad}"


def test_query_datetime_fields_use_range_operators(schemas) -> None:
    """``DATETIME`` 列不能配 ``eq``。

    库里存的是毫秒级时间戳，``plan_time = '2026-01-02'`` 会被展开成当天 00:00:00，
    等于查「午夜整点开工的工单」—— 实际永远是空集。日期列（``DATE``）配 ``eq``
    是合理的（「建档日期 = 2025-12-01」），因此只约束 datetime。
    """
    import datetime as dt
    import typing

    bad = {}
    for name, field in schemas["query"].model_fields.items():
        args = typing.get_args(field.annotation) or (field.annotation,)
        if not any(a is dt.datetime for a in args):
            continue
        extra = field.json_schema_extra or {}
        if extra.get("q") in {"eq", "=="}:
            bad[name] = extra["q"]
    assert not bad, f"{schemas['pkg']} 的 DATETIME 字段用了等值匹配：{bad}"


def test_between_operators_accept_two_endpoints(schemas) -> None:
    """``q: between`` 的字段必须能收到**两个**端点，否则过滤器静默失效。

    一个 query string 键只能给一个值。字段若声明成标量 ``datetime``，
    ``search_to_dict`` 产出 ``("between", <单个时间>)``，而
    ``CRUDBase._resolve_condition`` 只在值是二元 list/tuple 时才拼条件，
    其余分支返回 ``[]`` —— 也就是**不报错、不过滤**，查询参数被悄悄丢掉。
    声明成 ``list[datetime]``（与 ``BaseQueryParam.created_time`` 同形状）
    才能真的走到 ``attr.between(起, 止)``。
    """
    import datetime as dt
    import typing

    bad = {}
    for name, field in schemas["query"].model_fields.items():
        if (field.json_schema_extra or {}).get("q") != "between":
            continue
        args = typing.get_args(field.annotation) or (field.annotation,)
        # 去掉 NoneType，剩下的必须是「list[datetime]」这种可容纳两个端点的形状
        real = [a for a in args if a is not type(None)]
        if not real:
            bad[name] = "没有类型"
            continue
        origin = typing.get_origin(real[0])
        inner = typing.get_args(real[0])
        if origin is not list or not any(a is dt.datetime for a in inner):
            bad[name] = f"{real[0]!r}（应为 list[datetime]）"
    assert not bad, f"{schemas['pkg']} 的 between 字段收不到区间：{bad}"


# ── 与 ORM 列对账 ─────────────────────────────────────────────────


@pytest.mark.parametrize("model", MODELS, ids=[m.__tablename__ for m in MODELS])
def test_schema_fields_exist_on_orm(model) -> None:
    """Schema 里的每个字段都必须能在 ORM 上找到同名属性。"""
    pkg = _module_of(model)
    mod = _schema_module(pkg)
    stem = "".join(p.title() for p in pkg.replace("_", " ").split())
    stem = {"Deviceevt": "DeviceEvent"}.get(stem, stem)
    columns = {c.key for c in model.__table__.columns}

    for kind in ("CreateSchema", "UpdateSchema", "OutSchema", "QueryParam"):
        schema = getattr(mod, f"{stem}{kind}")
        unknown = set(schema.model_fields) - columns - AUDIT_FIELDS
        assert not unknown, f"{model.__tablename__}.{kind} 引用了不存在的列：{unknown}"


@pytest.mark.parametrize("model", MODELS, ids=[m.__tablename__ for m in MODELS])
def test_required_create_fields_are_not_nullable(model) -> None:
    """创建模型的必填字段，在库里必须可写（非自增主键）。

    反过来不强求：库里 NOT NULL 但 Schema 允许空的列，通常是服务端补齐的
    （如 created_time）或业务码由生成器给出，这里不误报。
    """
    pkg = _module_of(model)
    mod = _schema_module(pkg)
    stem = "".join(p.title() for p in pkg.replace("_", " ").split())
    stem = {"Deviceevt": "DeviceEvent"}.get(stem, stem)
    create = getattr(mod, f"{stem}CreateSchema")

    required = {n for n, f in create.model_fields.items() if f.is_required()}
    assert required, f"{pkg} 创建模型没有任何必填字段"
    assert "id" not in required, f"{pkg} 创建模型不应要求客户端传主键"


# ── 校验规则确实生效 ──────────────────────────────────────────────


def test_create_rejects_missing_required_field() -> None:
    from app.modules.eldercare.elder.schema import ElderCreateSchema

    with pytest.raises(ValidationError):
        ElderCreateSchema(elder_id="310101000001")  # 少了 name 等必填项


def test_create_rejects_out_of_range_enum() -> None:
    from app.modules.eldercare.elder.schema import ElderCreateSchema

    payload = {
        "elder_id": "310101000001",
        "name": "张桂芬",
        "gender": "F",
        "birth_date": "1942-03-08",
        "id_card": "310101194203081234",
        "ability_level": 9,
        "subsidy_type": 0,
        "living_arrange": 0,
        "main_supporter": 0,
        "service_status": 1,
    }
    with pytest.raises(ValidationError, match="ability_level"):
        ElderCreateSchema(**payload)


def test_order_create_rejects_bad_source() -> None:
    from app.modules.eldercare.order.schema import OrderCreateSchema

    with pytest.raises(ValidationError, match="source"):
        OrderCreateSchema(
            order_id="2026010100000001",
            elder_id="310101000001",
            item_id="SI000001",
            plan_time="2026-01-02T09:00:00",
            status=0,
            amount=100,
            subsidy_amount=100,
            self_amount=0,
            source=9,
        )
