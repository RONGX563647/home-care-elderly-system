"""rebrand framework defaults to eldercare platform

Revision ID: f1e2d3c4b5a6
Revises: c0d1e2f3a4b5
Create Date: 2026-12-15 23:40:00

框架自带的种子数据仍带着 FastapiAdmin 的品牌口径，而种子导入是「按表幂等」的：
库里已有 sys_param / sys_menu / sys_version 时不会重导，导致后台顶栏、登录页标题、
页脚版权、侧边栏「项目官网」外链与版本管理列表继续显示框架官网信息。

本迁移只改「仍是框架默认值」的行，管理员已自行修改过的内容保持不动；
头像里指向框架官网 CDN 的地址清空，前端回落到内置默认头像。
"""

from collections.abc import Sequence
import uuid

import sqlalchemy as sa
from alembic import op

revision: str = "f1e2d3c4b5a6"
down_revision: str | None = "c0d1e2f3a4b5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# 参数键 -> (框架默认值, 本系统取值)；仅当库中仍是框架默认值时才替换
PARAM_REWRITES: dict[str, tuple[str, str]] = {
    "sys_name": ("FastapiAdmin系统", "居家养老智慧服务管理系统"),
    "login_title": (
        "一款兼具设计美学与高效开发的后台系统",
        "居家养老智慧服务管理平台",
    ),
    "login_subtitle": (
        "提供安全、高效、可扩展的管理解决方案，助力企业数字化转型与业务增长。",
        "工单调度、服务留痕、补贴结算与行业监管，一张屏管好辖区为老服务。",
    ),
    "logo_url": ("https://service.fastapiadmin.com/api/v1/static/image/logo.svg", ""),
    "favicon": ("https://service.fastapiadmin.com/api/v1/static/image/favicon.ico", ""),
    "login_bg": ("https://service.fastapiadmin.com/api/v1/static/image/background.svg", ""),
    "copyright": ("Copyright © 2025-2027 service.fastapiadmin.com 版权所有", "Copyright © 2025-2027 居家养老智慧服务管理系统"),
    "keep_record": ("陕ICP备2025069493号-1", ""),
    "help_doc": ("https://docs.fastapiadmin.com", ""),
    "privacy": ("https://fastapiadmin.com/privacy", ""),
    "clause": ("https://fastapiadmin.com/clause", ""),
    "git_code": ("https://github.com/fastapi-admin/fastapi-admin", ""),
    "version": ("3.5.2", "1.0.0"),
}

FRAMEWORK_HOST = "%fastapiadmin.com%"

# 框架自带更新日志的版本号（内容里不一定出现 fastapiadmin 字样，按版本号兜底清理）
FRAMEWORK_VERSIONS = ("Unreleased", "V2.0", "V2.0.0稳定版本", "v3.0", "v3.4.1")

RELEASE_NOTE = {
    "version": "v1.0.0",
    "title": "居家养老智慧服务管理系统 1.0.0 首次发布",
    "date": "2026-12-15",
    "content": (
        "新增\n"
        "- 老人档案、服务资源、工单调度、告警中心、结算对账、回访投诉、统计报表、配置与审计八大业务模块\n"
        "- H5 移动端：首页总览、工单、补贴、我的\n"
        "- 角色体系：超级管理员 / 服务机构 / 民政监管员\n"
        "修复\n"
        "- 无"
    ),
    "description": "系统首个正式版本，覆盖 Excel 需求 FR-01~FR-20",
    "sort": 1,
    "status": 1,
    "require_re_login": False,
}


def upgrade() -> None:
    bind = op.get_bind()
    metadata = sa.MetaData()
    param = sa.Table("sys_param", metadata, autoload_with=bind)
    menu = sa.Table("sys_menu", metadata, autoload_with=bind)
    role_menu = sa.Table("sys_role_menus", metadata, autoload_with=bind)
    user = sa.Table("sys_user", metadata, autoload_with=bind)
    version = sa.Table("sys_version", metadata, autoload_with=bind)

    # 1. 系统参数：仅替换仍是框架默认值的行
    for key, (old_value, new_value) in PARAM_REWRITES.items():
        bind.execute(
            param.update()
            .where(param.c.config_key == key, param.c.config_value == old_value)
            .values(config_value=new_value)
        )
        # 框架写死在官网 CDN 上的品牌资源：无论是否被改过，都换成本地/内置资源，
        # 否则离线部署与内网环境下 logo 会 404
        if key in {"logo_url", "favicon", "login_bg"}:
            bind.execute(
                param.update()
                .where(param.c.config_key == key, param.c.config_value.like(FRAMEWORK_HOST))
                .values(config_value="")
            )

    # 2. 侧边栏「项目官网」外链（框架官网）连同权限关联一起删除
    official_ids = [
        row.id
        for row in bind.execute(
            sa.select(menu.c.id).where(menu.c.route_path == "/official-site")
        ).all()
    ]
    if official_ids:
        bind.execute(role_menu.delete().where(role_menu.c.menu_id.in_(official_ids)))
        bind.execute(menu.delete().where(menu.c.id.in_(official_ids)))

    # 3. 版本管理：清掉框架更新日志，写入本系统首个版本
    #    （种子导入按表幂等，这里删完不会自动重导，所以直接补一条）
    bind.execute(version.delete().where(version.c.version.in_(FRAMEWORK_VERSIONS)))
    bind.execute(version.delete().where(version.c.title.like("%fastapiadmin%")))
    bind.execute(version.delete().where(version.c.title.like("%gitee.com/tao__tao%")))
    bind.execute(version.delete().where(version.c.content.like("%fastapiadmin%")))
    bind.execute(version.delete().where(version.c.content.like("%gitee.com/tao__tao%")))

    exists = bind.execute(
        sa.select(version.c.id).where(version.c.version == RELEASE_NOTE["version"])
    ).first()
    if not exists:
        bind.execute(
            version.insert().values(
                **RELEASE_NOTE,
                uuid=str(uuid.uuid4()),
                is_deleted=False,
                created_time=sa.func.now(),
                updated_time=sa.func.now(),
            )
        )

    # 4. 头像指向框架官网 CDN 的记录清空，前端回落内置默认头像
    bind.execute(user.update().where(user.c.avatar.like(FRAMEWORK_HOST)).values(avatar=None))


def downgrade() -> None:
    # 品牌口径不可逆；保留空实现
    pass
