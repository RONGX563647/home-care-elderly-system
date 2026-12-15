"""居家养老业务域测试夹具。

两档测试
========
1. **结构测试**（默认跑）：SQLite 内存库，验证 ORM 映射、Schema 契约、CRUD 编排、
   Service 校验与路由注册。不需要 Docker、不需要网络，``pytest`` 直接跑。
2. **MySQL 集成测试**（``ELDERCARE_MYSQL=1`` 时跑）：连真实 MySQL 8.0，
   验证 DDL 与 ORM 列一致、分区裁剪生效、``sql/02_test_data.sql`` 的 3000+ 行
   数据各项勾稽不变量成立。CI 里用 ``docker run mysql:8.0`` 起库即可。

为什么用 SQLite 做结构测试
==========================
本域 DDL 里有 ``CHECK`` 约束、``RANGE COLUMNS`` 分区、``BIGINT UNSIGNED`` 等
MySQL 专有语法，SQLite 不支持。但结构测试关心的是「ORM 映射对不对、Service
编排对不对」，与引擎无关 —— ``create_all`` 在 SQLite 上跑通即证明映射自洽。
引擎相关的语义（分区、CHECK）由 MySQL 集成测试覆盖，两档互补，各自只测自己
真正能测的东西。
"""

from __future__ import annotations

import os
import sys
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

os.environ.setdefault("DATABASE_TYPE", "sqlite")
os.environ.setdefault("DATABASE_NAME", ":memory:")
os.environ.setdefault("SECRET_KEY", "eldercare-test-secret-key-not-a-real-secret")

from sqlalchemy import event  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402

from app.core.base_model import MappedBase  # noqa: E402
from app.core.base_schema import AuthSchema, CoreUserSchema  # noqa: E402
from app.modules.eldercare import MODELS  # noqa: E402


@pytest.fixture(scope="session")
def mysql_url() -> str:
    """MySQL 连接串；未设置 ELDERCARE_MYSQL 时跳过相关测试。"""
    url = os.getenv("ELDERCARE_MYSQL_URL", "")
    if os.getenv("ELDERCARE_MYSQL") != "1" or not url:
        pytest.skip("需要真实 MySQL：设置 ELDERCARE_MYSQL=1 与 ELDERCARE_MYSQL_URL")
    return url


@pytest.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    """每个测试一个独立的 SQLite 内存库，互不干扰。"""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)

    # SQLite 默认不校验外键，打开它才能让本域的 FK 语义与 MySQL 一致
    @event.listens_for(engine.sync_engine, "connect")
    def _fk_on(dbapi_conn, _record):  # pragma: no cover - 驱动回调
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # 只建业务表，避免把系统表一起拉进内存库
    tables = [MappedBase.metadata.tables[m.__tablename__] for m in MODELS]
    async with engine.begin() as conn:
        await conn.run_sync(lambda sync_conn: MappedBase.metadata.create_all(sync_conn, tables=tables))

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()
    await engine.dispose()


@pytest.fixture
def auth() -> AuthSchema:
    """超管身份 —— 绕过数据权限过滤，测试只关心业务逻辑本身。"""
    return AuthSchema(
        user=CoreUserSchema(id=1, username="admin", name="测试管理员", is_superuser=True),
    )


@pytest.fixture
def logged_in_auth() -> AuthSchema:
    """普通用户身份 —— 用于验证软删除过滤、数据权限等非超管路径。"""
    return AuthSchema(
        user=CoreUserSchema(id=2, username="worker", name="网格员", is_superuser=False),
    )
