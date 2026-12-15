# 居家养老智慧服务管理系统

《系统分析与设计》课程大作业 · 软件工程 2 班 · 刘荣翔（138032024056）、徐伟豪

本仓库包含课程作业的全部材料：需求分析与问题梳理、系统分析报告、三周任务计划，以及基于 FastApiAdmin 框架的后端工程与可交互原型。

## 目录结构

```
yanlao/
├── 居家养老管理系统——系统分析大作业项目报告(1).docx   # 系统分析大作业项目报告（正文 + 34 张图 + 31 张表）
├── 大作业+138032024056+刘荣翔(1).docx                # 个人大作业文档
├── 居家养老管理系统_三周任务计划.xlsx                # 三周任务计划（8 个工作表、60 项任务、39.0 人日）
├── 居家养老项目_问题分析与需求分析.xlsx              # 问题清单与需求追溯
├── 问题分析与修改需求.md                             # 修改需求说明
├── sql/                                              # 数据库脚本（21 张表 / 3288 行测试数据）
│   ├── 01_schema.sql                                 # MySQL 8.0 建表 DDL（分区、CHECK、外键）
│   ├── 02_test_data.sql                              # 测试数据（固定随机种子生成）
│   ├── 03_verify.sql                                 # 42 条一致性校验，期望全部返回 0
│   └── gen_test_data.py                              # 测试数据生成器
├── docs/database/                                    # 数据库设计说明书 + 7 张配图
│   ├── README.md
│   ├── diagrams/                                     # Graphviz / matplotlib 源文件
│   └── images/                                       # 渲染后的 PNG
├── prototype/                                        # 可交互原型（纯前端，无需构建）
│   ├── index.html
│   ├── css/styles.css
│   └── js/{app,store,ui,admin,mobile}.js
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

## 后端工程

`src/FastapiAdmin` 基于开源框架 **FastApiAdmin v3.4.1**（MIT License，<https://github.com/fastapiadmin/FastapiAdmin>）搭建。

- 技术栈：FastAPI + Vue3 + TypeScript + MySQL ≥ 8.0 + Redis ≥ 7.0
- 运行环境：Python ≥ 3.12、Node.js ≥ 20.0
- 详细启动、配置与部署说明见 [src/FastapiAdmin/README.md](src/FastapiAdmin/README.md)

> 本仓库为课程作业用途，清空了框架的上游提交历史后重新建立初始提交；框架原始代码的版权与许可声明见 `src/FastapiAdmin/LICENSE`（MIT）。

## 文档说明

报告第 7 章按 **3 周课程交付周期**（2026-12-15 至 2027-01-09，25 个有效工作日）编写。表 7-1 的经济可行性按系统在生产环境、覆盖全区 12 个街道的运行状态测算，与本课程 3 周交付不是同一口径——3 周交付只包含分析设计与原型验证，不含终端采购与全区推广支出。
