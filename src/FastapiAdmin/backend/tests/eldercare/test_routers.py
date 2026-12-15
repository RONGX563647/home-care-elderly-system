"""路由注册测试 —— 21 个模块的接口是否真的挂到了 /eldercare 下。

这组测试的价值在于拦住「模块写了但没注册」这类静默失败：
Python 不会因为少写一行 ``ELDERCARE_ROUTERS.append`` 而报错，接口只是
静默消失，直到联调才发现。这里直接读 FastAPI 的 OpenAPI 文档来对账，
比遍历 ``app.routes`` 可靠（本版本的 ``include_router`` 会用
``_IncludedRouter`` 包一层，外层对象没有 ``path`` 属性）。
"""

from __future__ import annotations

import pytest

from app.api.v1.routers import DOMAIN_CONTROLLERS
from app.modules.eldercare import ELDERCARE_ROUTERS, MODELS

#: 包名 → (业务码字段, 路由前缀片段)。业务码字段为 None 表示该表没有对外业务码，
#: 因此不应存在 ``detail-by-code`` 接口。
EXPECTED_MODULES = {
    "community": ("community_id", "community"),
    "elder": ("elder_id", "elder"),
    "family": (None, "family"),
    "address": ("address_id", "address"),
    "assessment": ("assess_id", "assessment"),
    "device": ("device_id", "device"),
    "deviceevt": (None, "device-event"),
    "alert": ("alert_id", "alert"),
    "provider": ("provider_id", "provider"),
    "caregiver": ("caregiver_id", "caregiver"),
    "service_item": ("item_id", "service-item"),
    "price_rule": (None, "price-rule"),
    "order": ("order_id", "order"),
    "order_log": (None, "order-log"),
    "bill": ("bill_id", "bill"),
    "payment": (None, "payment"),
    "subsidy": (None, "subsidy"),
    "complaint": ("complaint_id", "complaint"),
    "visit": (None, "visit"),
    "credit": (None, "credit"),
    "supervision": (None, "supervision"),
}


#: 只读聚合模块的路由前缀。它没有物理表，因此既不在 ``EXPECTED_MODULES`` 里，
#: 也不参与标准七件套 / detail-by-code / 每模块权限命名空间的参数化断言。
#: 显式列出而不是「凡是不在 EXPECTED_MODULES 里的都跳过」：后者会把「某个真实
#: 模块漏登记」也从断言里漏过去，测试就失去了对账意义。
STATS_SLUG = "stats"


@pytest.fixture(scope="module")
def openapi_paths() -> dict:
    """构建一次应用并取 OpenAPI paths（模块级复用，避免重复建 app）。"""
    from app import create_app

    app = create_app()
    return app.openapi()["paths"]


# ── 注册表本身 ────────────────────────────────────────────────────


def test_router_and_model_counts() -> None:
    # 21 张业务表各一个 CRUD 路由 + 1 个只读统计路由；MODELS 仍只有 21 个模型。
    assert len(ELDERCARE_ROUTERS) == 22
    assert len(MODELS) == 21


def test_eldercare_domain_is_registered() -> None:
    assert "/eldercare" in DOMAIN_CONTROLLERS
    assert DOMAIN_CONTROLLERS["/eldercare"] is ELDERCARE_ROUTERS


def test_router_prefixes() -> None:
    prefixes = {r.prefix for r in ELDERCARE_ROUTERS}
    expected = {f"/{slug}" for _code, slug in EXPECTED_MODULES.values()}
    assert prefixes == expected | {f"/{STATS_SLUG}"}


def test_router_tags_are_prefixed() -> None:
    """所有模块的 tag 统一以「居家养老-」开头，前端菜单才能按前缀聚合。"""
    for router in ELDERCARE_ROUTERS:
        assert router.tags, f"{router.prefix} 缺少 tags"
        for tag in router.tags:
            assert tag.startswith("居家养老-"), f"{router.prefix} 的 tag 不合规：{tag}"


# ── OpenAPI 路径 ──────────────────────────────────────────────────


def test_total_eldercare_path_count(openapi_paths: dict) -> None:
    eldercare = [p for p in openapi_paths if p.startswith("/eldercare/")]
    # 159 = 21 张表 × 7 个标准接口 + 6 个业务码表各多一个 detail-by-code；
    # 163 = 159 + 统计模块的 overview / settle / reconcile / report 四个只读接口。
    assert len(eldercare) == 163, f"期望 163 个接口，实际 {len(eldercare)}"


@pytest.mark.parametrize("name", ["overview", "settle", "reconcile", "report"])
def test_stats_endpoints_exist(openapi_paths: dict, name: str) -> None:
    """统计模块只有四个只读接口，不受上面七件套模板覆盖，单独钉住。"""
    path = f"/eldercare/{STATS_SLUG}/{name}"
    assert path in openapi_paths, f"缺少接口 {path}"


@pytest.mark.parametrize("slug", [slug for _code, slug in EXPECTED_MODULES.values()])
@pytest.mark.parametrize(
    "template",
    [
        "/eldercare/{slug}/detail/{{id}}",
        "/eldercare/{slug}/list",
        "/eldercare/{slug}/all",
        "/eldercare/{slug}/create",
        "/eldercare/{slug}/update/{{id}}",
        "/eldercare/{slug}/delete",
        "/eldercare/{slug}/restore",
    ],
)
def test_standard_endpoints_exist(openapi_paths: dict, slug: str, template: str) -> None:
    path = template.format(slug=slug)
    assert path in openapi_paths, f"缺少接口 {path}"


@pytest.mark.parametrize(
    "pkg,slug",
    [(pkg, slug) for pkg, (code, slug) in EXPECTED_MODULES.items() if code],
)
def test_detail_by_code_endpoint_exists(openapi_paths: dict, pkg: str, slug: str) -> None:
    code_field = EXPECTED_MODULES[pkg][0]
    path = f"/eldercare/{slug}/detail-by-code/{{{code_field}}}"
    assert path in openapi_paths, f"缺少接口 {path}"


@pytest.mark.parametrize(
    "pkg,slug",
    [(pkg, slug) for pkg, (code, slug) in EXPECTED_MODULES.items() if not code],
)
def test_tables_without_code_have_no_detail_by_code(openapi_paths: dict, pkg: str, slug: str) -> None:
    prefix = f"/eldercare/{slug}/detail-by-code/"
    assert not [p for p in openapi_paths if p.startswith(prefix)], (
        f"{pkg} 没有业务码，不应暴露 detail-by-code 接口"
    )


# ── 方法与权限 ────────────────────────────────────────────────────


def test_http_methods_are_conventional(openapi_paths: dict) -> None:
    """写接口的动词必须是 POST/PUT/DELETE/PATCH，读接口是 GET。"""
    expected = {
        "/detail/{id}": {"get"},
        "/list": {"get"},
        "/all": {"get"},
        "/create": {"post"},
        "/update/{id}": {"put"},
        "/delete": {"delete"},
        "/restore": {"patch"},
    }
    seen = 0
    for path, ops in openapi_paths.items():
        if not path.startswith("/eldercare/"):
            continue
        for suffix, methods in expected.items():
            if path.endswith(suffix):
                assert methods <= set(ops), f"{path} 的方法应为 {methods}，实际 {set(ops)}"
                seen += 1
    assert seen == 21 * 7, f"应校验 147 个写读接口，实际匹配 {seen}"


def test_every_operation_declares_permission(openapi_paths: dict) -> None:
    """所有业务接口都必须带 security 声明，否则等于裸奔。"""
    missing = []
    for path, ops in openapi_paths.items():
        if not path.startswith("/eldercare/"):
            continue
        for method, op in ops.items():
            if not op.get("security"):
                missing.append(f"{method.upper()} {path}")
    assert not missing, "以下接口缺少权限声明：\n" + "\n".join(missing)


def test_permissions_are_named_per_module() -> None:
    """权限串形如 ``module_eldercare:<pkg>:<action>``，便于按模块批量授权。

    权限串只存在于 ``Security(AuthPermission([...]))`` 的依赖对象上，OpenAPI 文档
    只记录 security scheme 名字、不记录 scope，因此这里直接遍历路由依赖树。
    """
    import re

    pattern = re.compile(r"^module_eldercare:[a-z_]+:(query|detail|create|update|delete)$")

    def collect(dependant) -> list[str]:
        found: list[str] = []
        if hasattr(dependant.call, "permissions"):
            found.extend(dependant.call.permissions)
        for sub in dependant.dependencies:
            found.extend(collect(sub))
        return found

    checked = 0
    for router in ELDERCARE_ROUTERS:
        for route in router.routes:
            for perm in collect(route.dependant):
                assert pattern.match(perm), f"{route.path} 的权限串不合规：{perm}"
                checked += 1
    # 163 = 21 张表 × 7 条 + 6 条 detail-by-code + 统计模块 4 条 stats:query
    assert checked == 163, f"应校验 163 条权限声明，实际 {checked}"


def test_each_module_uses_its_own_permission_namespace() -> None:
    """权限串的包名段必须与路由前缀一致，避免复制粘贴串味。"""
    def collect(dependant) -> list[str]:
        found: list[str] = []
        if hasattr(dependant.call, "permissions"):
            found.extend(dependant.call.permissions)
        for sub in dependant.dependencies:
            found.extend(collect(sub))
        return found

    slug_to_pkg = {slug: pkg for pkg, (_code, slug) in EXPECTED_MODULES.items()}
    # 统计模块不在 EXPECTED_MODULES（没有表），但它同样遵守「包名段 = 前缀」。
    slug_to_pkg[STATS_SLUG] = STATS_SLUG
    for router in ELDERCARE_ROUTERS:
        pkg = slug_to_pkg[router.prefix.strip("/")]
        for route in router.routes:
            for perm in collect(route.dependant):
                assert perm.split(":")[1] == pkg, (
                    f"{route.path} 的权限串 {perm} 与模块 {pkg} 不匹配"
                )


def test_summaries_are_chinese(openapi_paths: dict) -> None:
    for path, ops in openapi_paths.items():
        if not path.startswith("/eldercare/"):
            continue
        for method, op in ops.items():
            summary = op.get("summary", "")
            assert summary, f"{method.upper()} {path} 缺少 summary"
            assert any("一" <= ch <= "鿿" for ch in summary), (
                f"{method.upper()} {path} 的 summary 不是中文：{summary}"
            )
