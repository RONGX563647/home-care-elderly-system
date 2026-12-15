# 部署手册 —— 居家养老智慧服务管理系统

> 本文只讲「怎么把系统跑起来、跑对」。
> 数据库设计见 [数据库设计说明书](database/README.md)，接口与模块结构见
> [src/FastapiAdmin/README.md](../src/FastapiAdmin/README.md)。

---

## 1. 交付形态

| 组件 | 内容 | 技术栈 |
|---|---|---|
| 后端 | 业务接口 `/api/v1/eldercare/**`（163 条路由）+ 框架系统接口 | FastAPI + SQLAlchemy 2.0（async）+ Pydantic v2 |
| Web 管理后台 | 10 个业务页面（工作台、工单、资源、老人档案、预警、结算、投诉、报表、配置、审计） | Vue 3 + TypeScript + Element Plus |
| 移动端 H5 | 老人/家属端页面 | UniApp（Vue 3）编译为 H5 |
| 数据库 | 21 张业务表 + 42 条勾稽不变量 | MySQL 8.0（InnoDB / utf8mb4） |
| 缓存 | 会话、验证码、限流 | Redis 6/7 |

最小可运行组合是「MySQL + Redis + 后端」，前端可以是本地 dev server 也可以是 Nginx 静态托管。

---

## 2. 环境要求

| 组件 | 版本 | 说明 |
|---|---|---|
| Python | ≥ 3.12 | 后端使用 `datetime.UTC`、`zip(strict=)` 等 3.10+ 特性 |
| Node.js | ≥ 20 + pnpm | 前端构建 |
| MySQL | 8.0+ | 需要 `CHECK` 约束与 `RANGE COLUMNS` 分区，5.7 不支持 |
| Redis | 6.x / 7.x | 演示环境可省，但会话与限流会退化 |
| Docker | 20.10+（可选） | 走容器部署时需要 |

---

## 3. 方式一：本地直接运行（开发 / 答辩演示）

### 3.1 建库并导入 DDL

SQL 脚本**不含 `CREATE DATABASE` / `USE`**——库名由环境决定，写死在脚本里反而不好用。所以先建库，再按库导入：

```bash
mysql -uroot -p -e "CREATE DATABASE IF NOT EXISTS ylms DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_general_ci"

mysql -uroot -p ylms < sql/01_schema.sql       # 21 张表 + 分区 + CHECK + 外键
mysql -uroot -p ylms < sql/02_test_data.sql    # 3288 行演示数据（仅演示环境）
mysql -uroot -p ylms < sql/03_verify.sql       # 42 条勾稽，全部应返回 0
```

`03_verify.sql` 的输出里每一行的 `returned_rows` 都必须是 `0`；任何一个非 0 都说明数据有问题，不要继续往下走。

> **用 SQLite 演示也要灌这批数据。** 上面两份 MySQL 脚本无法直接在 SQLite 上执行（`SET FOREIGN_KEY_CHECKS`、反引号、`/*! */` 可执行注释）。ORM 自举只建表不灌数，而 web 后台在「能连上后端但业务表全空」时会回落到内置演示数据（并在控制台警告）——答辩时就会看到「已连后端」却是本地种子。要跑真数据：

```bash
# 1) 先让后端在目标库上建表（起一次，出现 startup complete 后停掉即可）
ENVIRONMENT=dev DATABASE_NAME=ylms_demo python -m uvicorn app:create_app --factory --port 8013
# 2) 导入演示业务数据（可重复执行；--reset 先清表，--only 只灌指定表，--dry-run 只看不写）
python scripts/seed_demo_data.py --db ylms_demo.db --reset
```

脚本用标准库 `sqlite3` 直连文件、不依赖 ORM/FastAPI 运行时，只翻译 `INSERT` 语句，金额列保持整数（分），并在导入后核对「每条 INSERT 实际写入行数 == VALUES 元组数」。

### 3.2 配置后端

```bash
cd src/FastapiAdmin/backend
cp env/.env.example env/.env.dev
```

改 `env/.env.dev` 中这几项：

```ini
ENVIRONMENT = dev
DATABASE_TYPE = mysql          # 默认 sqlite，演示时两种都行
DATABASE_HOST = 127.0.0.1
DATABASE_PORT = 3306
DATABASE_NAME = ylms
DATABASE_USER = root
DATABASE_PASSWORD = <你的口令>
# 库结构由 sql/01_schema.sql 建，索引名按 uk_*/idx_* 手写；
# ORM 的 index=True 会生成 ix_t_*，两者不同名，dev 自动比对会尝试删旧建新并失败
# （1553 Cannot drop index 'uk_address_elder': needed in a foreign key constraint）。
# 用 SQL 脚本建库时必须关掉自动迁移比对。
AUTO_MIGRATE = False
REDIS_HOST = 127.0.0.1
SERVER_PORT = 8001
DEMO_ENABLE = True             # 演示环境放开写操作
```

> `ENVIRONMENT` 只接受 `dev` / `prod`。写成 `test` 之类的值会在启动时直接抛
> Pydantic 校验错误——这是框架的枚举约束，不是配置读错。

### 3.3 启动

```bash
# 首次启动会跑 alembic 迁移并导入框架种子数据（菜单、字典、演示账号）
.venv/Scripts/python main.py run --env=dev      # Windows
# uv run main.py run --env=dev                  # 使用 uv 时
```

启动成功的标志是日志里出现迁移完成与 `Uvicorn running on http://127.0.0.1:8001`。
打开 `http://127.0.0.1:8001/docs` 能看到 `/api/v1/eldercare` 分组即可。

**关键一步：导入业务菜单种子。** 框架的菜单种子（`backend/sql/sys_menu.json`）是**按表幂等**的——`sys_menu` 已有数据就整表跳过。所以库里已存在框架菜单时，本次新增的「居家养老」菜单不会被补上，前端侧边栏因此看不到 `/ylms` 分组。处理办法二选一：

```bash
# A. 直接补菜单：清空 sys_menu 后重启（会重导框架菜单 + 居家养老菜单）
mysql -uroot -p ylms -e "DELETE FROM sys_menu;"
# 重启后端即可

# B. 手工从前端内置路由进入：VITE_ACCESS_MODE=mixed 时前端自带 /ylms 路由表，
#    不依赖后端菜单也能访问页面（权限校验仍走 access_permission）
```

### 3.4 启动前端

```bash
cd src/FastapiAdmin/frontend/web
pnpm install
pnpm run dev            # 默认 http://127.0.0.1:5180
```

浏览器打开 5180 端口，用 `admin / 123456` 登录，左侧应出现「居家养老」分组。

> 若菜单不显示：先确认后端 `/api/v1/system/menu/routes` 里返回了 `YlmsRoot`；
> 没有则是 3.3 的种子问题。其次确认 `frontend/web/.env` 的
> `VITE_ACCESS_MODE = mixed`（纯后端模式只认数据库菜单）。

### 3.5 移动端 H5

```bash
cd src/FastapiAdmin/frontend/app
pnpm install
pnpm run dev:h5
```

开发态默认监听 IPv6；从别的机器访问时把 `--host 0.0.0.0` 显式带上。

---

## 4. 方式二：Docker 部署

### 4.1 前置：把业务 SQL 同步进初始化目录

compose 把 `docker/mysql/init` 挂成 MySQL 官方镜像的 `/docker-entrypoint-initdb.d`，
容器**首次**启动时会按文件名顺序执行里面的脚本。业务 DDL 的源文件在仓库根的
`sql/` 下（同时被 `tests/eldercare` 的真库测试读取），所以先在构建机同步一次：

```bash
cd src/FastapiAdmin
./scripts/sync-sql-to-docker.sh           # 拷 01_schema.sql / 02_test_data.sql
./scripts/sync-sql-to-docker.sh --check   # 校验副本是否过期（过期返回 1）
```

不执行这一步，空库启动后只能靠 ORM `create_all` 建表：表能出来，但 **CHECK
约束、月分区、命名外键全部丢失**，`03_verify.sql` 的 42 条勾稽也就失去了前提。
`02_test_data.sql` 是演示数据，生产库应改为不放这一份（删掉 `docker/mysql/init/02_test_data.sql` 即可）。

### 4.2 起栈

```bash
cd src/FastapiAdmin
cp docker/.env.example docker/.env     # 填 MYSQL_ROOT_PASSWORD / MYSQL_PASSWORD / REDIS_PASSWORD
./deploy.sh local                      # docker compose up -d --build（Nginx + 后端 + Redis）
```

MySQL 是可选 profile（框架默认走 PostgreSQL），演示环境用 MySQL 时：

```bash
docker compose -f docker/docker-compose.yaml --env-file docker/.env --profile mysql up -d mysql
```

### 4.3 初始化结构

容器首启会自动执行 4.1 同步进去的两份 SQL。验证：

```bash
docker exec -it mysql mysql -uroot -p"$MYSQL_ROOT_PASSWORD" ylms < /dev/stdin <<'SQL'
SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='ylms';   -- 21
SELECT COUNT(*) FROM t_elder;                                              -- 160
SQL
```

想跑 42 条勾稽，把 `sql/03_verify.sql` 从宿主机灌进去：

```bash
docker exec -i mysql mysql -uroot -p"$MYSQL_ROOT_PASSWORD" ylms < sql/03_verify.sql
```

### 4.4 数据卷

`mysql_data` 是命名卷。**初始化脚本只在空卷首启时执行一次**——改了 SQL 想重来：

```bash
docker compose -f docker/docker-compose.yaml down
docker volume rm fastapiadmin_mysql_data    # 卷名前缀取决于 compose 项目名
```

生产环境不要动这一步（会删库），改动走 Alembic 迁移。

---

## 5. 权限与菜单

- 每个业务路由都带 `AuthPermission`（形如 `module_eldercare:order:query`），共 105 个权限串，
  与 `backend/sql/sys_menu.json` 里「居家养老」按钮的权限逐条对应；
- 超级管理员（`is_superuser`）绕过权限检查，非超管必须由角色授予菜单权限后才能访问；
- 新增或调整业务模块时，三处必须同步：路由装饰器、`sys_menu.json` 的按钮、角色授权。
  `backend/tests/test_permission_matrix.py` 会校验「后端权限 ⊆ 菜单种子」，漏一处就红。

---

## 6. 验证清单（交付前逐项打勾）

| 项 | 命令 / 操作 | 期望 |
|---|---|---|
| 单元与行为测试 | `cd backend && .venv/Scripts/python -m pytest tests/eldercare -q` | `835 passed, 11 skipped` |
| 真库集成测试 | `ELDERCARE_MYSQL=1 ELDERCARE_MYSQL_URL=mysql+aiomysql://root@127.0.0.1:13306/ylms` + pytest | 11 条全部通过 |
| DDL 与种子 | `mysql ... < sql/03_verify.sql` | 42 条全部返回 0 |
| 代码检查 | `cd backend && .venv/Scripts/python -m ruff check app --no-fix` | `All checks passed!` |
| 接口文档 | 打开 `/docs` | 有 `/api/v1/eldercare` 分组，163 条路由 |
| 前端菜单 | 登录后侧边栏 | 有「居家养老」及 10 个页面 |
| 造数一致性 | `sync-sql-to-docker.sh --check` | 返回 0 |

---

## 7. 常见问题

**Q: 后端起来了但 `/api/v1/eldercare/**` 全是 404。**
路由由 `app/api/v1/routers.py` 汇总 `ELDERCARE_ROUTERS` 后挂在 `/eldercare` 下。
404 先看进程是不是旧代码（重启），再看 `app/modules/eldercare/__init__.py` 是否把模块列进了注册表。

**Q: 登录报「演示环境，禁止操作」或 400。**
`DEMO_ENABLE=True` 时框架对部分写操作有额外限制；登录本身在 SQLite 下还有时序相关问题（框架侧已知）。
演示请用 MySQL + `DEMO_ENABLE=True`，或按 `docker/.env.example` 的 `SINGLE_SESSION_BYPASS_DEMO` 调整。

**Q: 前端页面能打开但列表为空。**
业务页面本身不直接调 `/eldercare`（演示数据内置在前端 store）。若要接真后端，
需在 `frontend/web/src/views/ylms` 里接 `src/api` 的请求层——这是当前未完成的一步，
见 §8。

**Q: `2026-1` 这样的补贴月份被拒。**
补贴月份按 `yyyy-MM` 严格匹配。放宽的话「2026-1」与「2026-01」会被当成两个不同的
月度键，月度唯一规则就形同虚设。

**Q: 分区表报 `ERROR 1493`。**
`pmax` 已占用 `MAXVALUE`，不能 `ADD PARTITION`，只能 `REORGANIZE PARTITION pmax`
拆出新月分区。详见[数据库设计说明书 §14.2](database/README.md)。

---

## 8. 已知未完成项

以下不是部署故障，而是交付范围内的已知缺口，写在这里避免误判：

1. **前端未接后端业务接口。** `frontend/web/src/views/ylms/**` 的 10 个页面使用前端内置种子数据
   （`seed.ts`）渲染，尚未调用 `/api/v1/eldercare/**`；`frontend/web/src/api` 下也没有 eldercare 请求层。
   后端接口本身完整、有测试覆盖，接前端属于下一步工作。
2. **移动端 H5 与后端同样未联通。**
3. ~~报告 §9.1 的技术栈表述与实际不一致（写的是 Vue 3 + Spring Boot，实际是 FastAPI + SQLAlchemy 2.0）~~
   ——已于 2026-12-15 同步：主报告 §9.1/§9.2 与表 9-1、两份个人实验报告均已改为 FastAPI + SQLAlchemy 2.0 /
   Vue 3 + Element Plus / uni-app，以本手册与代码为准。详见 `docs/report/范围与问题任务完成文档.md` §7.3。
