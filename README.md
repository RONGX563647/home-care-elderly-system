# 居家养老智慧服务管理系统

《系统分析与设计》课程大作业 · 软件工程 2 班 · 刘荣翔（138032024056）、徐伟豪

本仓库包含课程作业的全部材料：需求分析与问题梳理、系统分析报告、三周任务计划，以及基于 FastApiAdmin 框架的后端工程与可交互原型。

## 目录结构

```
yanlao/
├── 居家养老管理系统——系统分析大作业项目报告(1).docx   # 系统分析大作业项目报告（正文 + 33 张图 + 31 张表）
├── 大作业+138032024056+刘荣翔(1).docx                # 个人大作业文档
├── 居家养老管理系统_三周任务计划.xlsx                # 三周任务计划（8 个工作表、60 项任务、39.0 人日）
├── 居家养老项目_问题分析与需求分析.xlsx              # 问题清单与需求追溯（70 条问题 / FR-20 / NFR-14）
├── sql/                                              # 数据库脚本（21 张表 / 3288 行测试数据）
│   ├── 01_schema.sql                                 # MySQL 8.0 建表 DDL（分区、CHECK、外键）
│   ├── 02_test_data.sql                              # 测试数据（固定随机种子生成）
│   ├── 03_verify.sql                                 # 42 条一致性校验，期望全部返回 0
│   └── gen_test_data.py                              # 测试数据生成器
├── docs/
│   ├── DEPLOY.md                                     # 部署手册：本地运行、Docker、验证清单、已知缺口
│   ├── database/                                     # 数据库设计说明书 + 7 张配图
│   │   ├── README.md
│   │   ├── diagrams/                                 # Graphviz / matplotlib 源文件
│   │   └── images/                                   # 渲染后的 PNG
│   └── report/                                       # 报告的配套说明
│       ├── 范围与问题任务完成文档.md                 # W1「范围与问题」的完成记录与校验证据
│       └── 问题分析与修改需求.md                     # 开工前的诊断：29 项问题分级与修改需求清单
├── prototype/                                        # 可交互原型（纯前端，无需构建）
│   ├── index.html
│   ├── css/styles.css
│   └── js/{app,store,ui,admin,mobile}.js
├── _work/                                            # 报告过程脚本与校验产物（已 gitignore）
│   ├── apply_scope*.py                               # 逐轮改写报告的分步脚本
│   ├── mkfigs.py / mkfig84.py                        # 重绘图 2-1～2-4、4-1、4-3、6-1、8-4
│   ├── export_pdf.py                                 # 用 Word 更新域与目录后导出 report.pdf
│   ├── verify_scope.py                               # 十项一键校验，返回码 0 为通过
│   └── report.pdf                                    # 校验用的 70 页导出件
└── src/FastapiAdmin/                                 # 后端工程（基于 FastApiAdmin 框架）
    ├── backend/                                      # FastAPI + SQLAlchemy + Alembic
    ├── frontend/                                     # Vue3 + TypeScript 三端
    ├── docker/                                       # 容器编排
    └── deploy.sh
```

## 数据库

完整的数据库设计见 **[docs/database/README.md](docs/database/README.md)**（实体关系图、状态机、金额勾稽、分区策略、21 张表的数据字典、与报告的差异清单）。

脚本里不含 `CREATE DATABASE` / `USE`，库名由部署环境决定，所以先建库再按库导入：

```bash
# 0. 建库
mysql -uroot -p -e "CREATE DATABASE IF NOT EXISTS ylms DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_general_ci"

# 1. 建表 → 2. 灌测试数据 → 3. 校验
mysql -uroot -p ylms < sql/01_schema.sql
mysql -uroot -p ylms < sql/02_test_data.sql
mysql -uroot -p ylms < sql/03_verify.sql   # 42 条检查，全部应返回 0
```

业务实体与 ORM 层位于 `src/FastapiAdmin/backend/app/modules/eldercare/`，21 个模块按 `model / schema / crud / service / controller` 五层组织，统一继承 `base/` 下的 `EldercareBase`、`EldercareCRUD`、`EldercareService`。模块代码由 `app/modules/eldercare/gen_modules.py` 按规格生成。

**部署与运行**（本地直跑 / Docker / 交付前验证清单 / 已知缺口）见 **[docs/DEPLOY.md](docs/DEPLOY.md)**。

```bash
cd src/FastapiAdmin/backend

# 单元 / 行为测试（SQLite 内存库，默认）
.venv/Scripts/python -m pytest tests/eldercare -q

# 加上真库集成测试（DDL 加载、3288 行基线、42 条勾稽、分区裁剪）
ELDERCARE_MYSQL=1 ELDERCARE_MYSQL_URL=mysql+aiomysql://root@127.0.0.1:13306/ylms \
  .venv/Scripts/python -m pytest tests/eldercare -q
```

## 快速预览原型

```bash
cd prototype
python -m http.server 8791
# 浏览器打开 http://127.0.0.1:8791
```

原型为纯静态页面，无需安装依赖；管理端、移动端（H5）两套界面可在页内切换。

## 前端（移动端 H5 / 后台 Web）

两套前端都落在 `src/FastapiAdmin/frontend/` 下，复用 FastApiAdmin 的工程与组件体系，业务页面集中在 `ylms` 目录：

| 端 | 工程 | 开发命令 | 地址 | 业务入口 |
| --- | --- | --- | --- | --- |
| 移动端 H5 | `frontend/app`（uni-app + Vue3 + wot-ui） | `npm run dev:h5` | <http://localhost:5190/app/> | 四个 tab：首页 / 工单 / 补贴 / 我的，按角色（老人 / 家属 / 护理员）渲染；「我的 → 切换角色」可切换演示身份 |
| 后台 Web | `frontend/web`（Vue3 + Vite） | `pnpm dev` | <http://localhost:5180> | 登录后侧栏「居家养老」分组：看板、工单、老人档案、服务商与项目、告警、结算、投诉评价、报表、配置、审计 |

### 移动端 H5（`frontend/app`）

- 页面：`src/pages/{index,work,subsidy,mine}` 四个固定 tab；路由由 `pages.config.ts` 经 `definePage` 生成。
- 弹层：`src/components/Yl*.vue` 统一挂在 `src/layouts/tabbar.vue` 的 `YlmsSheets` 上，页面只改 `src/ylms/ui.ts` 里的开关。
- 状态：`src/ylms/store.ts`（角色偏好 + 业务状态，落 `localStorage`）+ `seed.ts`（与后台共用的种子数据）；「我的 → 重置示范数据」可恢复初始状态。
- 与后端联调：`src/api/module_eldercare/`（alova）覆盖 15 个业务模块的查询与账单支付，`src/ylms/api.ts` 负责 DTO → 种子形态映射；`App.vue` 的 `onLaunch` 调一次 `hydrate()`，有登录态时按分片合并后端数据，任一分片为空或失败即保留该片种子。
- 覆盖流程：一键呼叫 SOS（3 秒倒计时 → 调度接听 → 本人确认安全）、服务预约（资格 / 余额 / 未付账单校验）、账单支付与家属代付、评价、补贴查询与申诉、家属切换照护对象与授权、护理员接单 / 拒单 / 扫码签到（含定位偏差异常签到）/ 服务留痕 / 签退 / 服务凭证。

### 后台 Web（`frontend/web`）

- 页面：`src/views/ylms/{dashboard,orders,elders,resources,alerts,settle,complaints,reports,config,audit}`，弹窗组件与页面同目录。
- 数据：`src/views/ylms/data/seed.ts` 为本地种子（与 H5 同源口径），`src/views/ylms/shared/store.ts` 承载状态机、金额计算与审计写入。
- 与后端联调：`src/api/module_eldercare/` 覆盖 21 个业务模块的 CRUD 与 `/eldercare/stats/*` 统计接口；页面外壳挂载时自动从后端拉取一次全量数据并**整体替换**，页头状态标签显示「已连接后端 / 演示数据」。后端不可达、无权限或业务库为空（未导入 `sql/02_test_data.sql`）时自动回落本地种子，演示不白屏。

### 构建

```bash
cd src/FastapiAdmin/frontend/app && npm run build:h5   # 产物 frontend/app/dist/build/h5
cd src/FastapiAdmin/frontend/web && pnpm build         # 产物 frontend/web/dist
```


## 后端工程

`src/FastapiAdmin` 基于开源框架 **FastApiAdmin v3.4.1**（MIT License，<https://github.com/fastapiadmin/FastapiAdmin>）搭建。

- 技术栈：FastAPI + Vue3 + TypeScript + MySQL ≥ 8.0 + Redis ≥ 7.0
- 运行环境：Python ≥ 3.12、Node.js ≥ 20.0
- 详细启动、配置与部署说明见 [docs/DEPLOY.md](docs/DEPLOY.md)（框架自身说明见 [src/FastapiAdmin/README.md](src/FastapiAdmin/README.md)）

> 本仓库为课程作业用途，清空了框架的上游提交历史后重新建立初始提交；框架原始代码的版权与许可声明见 `src/FastapiAdmin/LICENSE`（MIT）。

## 文档说明

报告第 7 章按 **3 周课程交付周期**（2026-12-15 至 2027-01-09，25 个有效工作日）编写。表 7-1 的经济可行性按系统在生产环境、覆盖全区 12 个街道的运行状态测算，与本课程 3 周交付不是同一口径——3 周交付只包含分析设计与原型验证，不含终端采购与全区推广支出。
