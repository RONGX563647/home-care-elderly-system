"""common_util 常用树/字节/查询转换分支测试。"""

from types import SimpleNamespace

import pytest
from pydantic import BaseModel, Field

from app.core.exceptions import CustomException
from app.utils.common_util import (
    bytes2file_response,
    bytes2human,
    compute_menu_route_first_segment,
    get_child_id_map,
    get_child_recursion,
    get_parent_id_map,
    get_parent_recursion,
    get_random_character,
    recursive_to_tree,
    search_to_dict,
    traversal_to_tree,
    uuid4_str,
)


class _Query(BaseModel):
    name: str | None = Field(default=None, json_schema_extra={"q": "like"})
    created_time: list[str] | None = None
    begin_date_start: str | None = None
    begin_date_end: str | None = None


class _TimeRangeQuery(BaseModel):
    """业务时间列的真实形状：``list`` + ``q: between``（见 ``gen_modules.query_line``）。"""

    plan_time: list[str] | None = Field(default=None, json_schema_extra={"q": "between"})


def test_ids_random_and_uuid() -> None:
    assert len(get_random_character()) == 32
    assert len(uuid4_str()) == 36


def test_search_to_dict() -> None:
    assert search_to_dict(None, {"x": 1}) == {"x": 1}
    assert search_to_dict(None) is None
    q = _Query(name="a", created_time=["x", "y"], begin_date_start="s", begin_date_end="e")
    d = search_to_dict(q)
    assert d is not None
    assert d["name"] == ("like", "a")
    assert d["created_time"] == ("between", ["x", "y"])
    assert d["begin_date"] == ("between", ["s", "e"])


def test_search_to_dict_does_not_double_wrap_time_ranges() -> None:
    """``*_time`` 数组 + ``q: between`` 只能得到一个 ``between`` 元组。

    业务时间列（``plan_time`` / ``trigger_time`` …）声明成 ``list[datetime]``
    并带 ``q: between`` 标记。``search_to_dict`` 先按「数组 + ``_time`` 后缀」
    转一次，随后按字段标记又包一次的话，结果是
    ``("between", ("between", [起, 止]))`` —— ``_resolve_condition`` 只在
    第二项是二元 list/tuple 时才生成条件，包错一层就退化成空条件，
    过滤器**静默失效**（既不报错也不筛数据），只有端到端断言能发现。
    """
    d = search_to_dict(_TimeRangeQuery(plan_time=["2026-01-01", "2026-01-31"]))
    assert d is not None
    value = d["plan_time"]
    assert isinstance(value, tuple) and len(value) == 2
    op, operand = value
    assert op == "between"
    # 第二项必须是「两个端点的序列」，不能又是 (op, ...) 元组
    assert isinstance(operand, list), f"被重复包裹了：{value!r}"
    assert not any(isinstance(x, tuple) for x in operand), f"端点是元组：{value!r}"
    assert list(operand) == ["2026-01-01", "2026-01-31"]


@pytest.mark.parametrize("endpoints", [["2026-01-01"], ["2026-01-01", "2026-02-01", "2026-03-01"]])
def test_search_to_dict_rejects_wrong_endpoint_count(endpoints: list[str]) -> None:
    """区间过滤给错端点数必须报错，不能静默返回全表。

    一个端点的 ``plan_time=[x]`` 会让 ``("between", [x])`` 落到
    ``_resolve_condition`` 的 ``len == 2`` 判据之外，函数返回空条件 ——
    SQL 不带任何过滤，调用方拿到全表却以为筛过了。这类「查了等于没查」
    的静默失败在报表页尤其危险，因此在参数转换处就抛 ValueError（HTTP 400）。
    """
    with pytest.raises(ValueError, match="区间过滤"):
        search_to_dict(_TimeRangeQuery(plan_time=endpoints))


def test_parent_child_maps_and_recursion() -> None:
    rows = [SimpleNamespace(id=1, parent_id=None), SimpleNamespace(id=2, parent_id=1), SimpleNamespace(id=3, parent_id=2)]
    pmap = get_parent_id_map(rows)
    assert pmap == {1: None, 2: 1, 3: 2}
    assert get_parent_recursion(3, pmap) == [3, 2, 1]
    with pytest.raises(CustomException):
        get_parent_recursion(2, {2: 2})
    cmap = get_child_id_map(rows)
    assert cmap[1] == [2] and cmap[2] == [3]
    assert get_child_recursion(1, cmap) == [1, 2, 3]


def test_trees() -> None:
    nodes = [
        {"id": 1, "parent_id": None},
        {"id": 2, "parent_id": 1},
        {"id": 3, "parent_id": 99},
    ]
    tree = traversal_to_tree(nodes)
    # 父节点 99 不存在：孤儿节点不得提升为根，直接忽略
    assert {n["id"] for n in tree} == {1}
    assert tree[0]["children"][0]["id"] == 2
    assert recursive_to_tree(nodes)[0]["children"][0]["id"] == 2
    assert recursive_to_tree([]) == []


def test_bytes_and_stream() -> None:
    assert bytes2human(0) == "0.0B"
    assert bytes2human(1024) == "1.0KB"
    assert bytes2human(1024**2) == "1.0MB"
    assert list(bytes2file_response(b"abc")) == [b"abc"]


def test_menu_route_segment() -> None:
    assert compute_menu_route_first_segment(None, "system", None) == "module_system"
    assert compute_menu_route_first_segment(None, "module_system", None) == "module_system"
    with pytest.raises(CustomException):
        compute_menu_route_first_segment(None, "", None)
