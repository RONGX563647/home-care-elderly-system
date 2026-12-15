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
