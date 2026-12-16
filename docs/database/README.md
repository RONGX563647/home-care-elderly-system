# 居家养老管理系统 数据库设计说明书

| 项目 | 内容 |
|---|---|
| 系统名称 | 居家养老服务管理平台（YLMS） |
| 文档版本 | v1.0 |
| 编写日期 | 2026-12-15 |
| 对应代码 | `src/FastapiAdmin/backend/app/modules/eldercare/` |
| 对应脚本 | `sql/01_schema.sql`、`sql/02_test_data.sql`、`sql/03_verify.sql` |
| 目标数据库 | MySQL 8.0.45（InnoDB / utf8mb4） |
| 表规模 | 21 张业务表 · 3688 行测试数据 |

---

## 目录

1. [设计目标与范围](#1-设计目标与范围)
2. [总体设计](#2-总体设计)
3. [命名与通用约定](#3-命名与通用约定)
4. [实体关系总图](#4-实体关系总图)
5. [核心表结构详解](#5-核心表结构详解)
6. [状态机与勾稽规则](#6-状态机与勾稽规则)
7. [索引与分区策略](#7-索引与分区策略)
8. [金额与精度的处理](#8-金额与精度的处理)
9. [软删除与审计](#9-软删除与审计)
10. [数据字典（全表）](#10-数据字典全表)
11. [测试数据设计](#11-测试数据设计)
12. [一致性与验证](#12-一致性与验证)
13. [ORM 层实现映射](#13-orm-层实现映射)
14. [部署与运维](#14-部署与运维)

---

## 1. 设计目标与范围

### 1.1 业务背景

本系统面向某市 A 区（12 个街道、60 岁以上老人 12.6 万）的居家养老服务管理，覆盖「建档—评估—预约—派单—服务—结算—监管」全链路。数据库要支撑六类核心业务动作：

| 业务动作 | 频率量级 | 数据特征 |
|---|---|---|
| 老人建档与评估 | 低（一次性 + 年度复评） | 写少读多，字段多，合规要求高 |
| 工单受理与派单 | 高（日均千级） | 强状态机，多人并发操作同一行 |
| 服务签到签退 | 极高（每单 2 次以上） | 追加写，只读历史，天然适合分区 |
| 账单生成与支付 | 中（日终批处理） | 金额必须勾稽平衡，不可篡改 |
| 补贴申报与审核 | 低（按月） | 与人、月、类型强相关，需唯一约束 |
| 服务商监管与信用 | 低（按季度） | 汇总型数据，可重算 |

### 1.2 设计目标

1. **可勾稽**：工单金额、账单金额、支付流水、补贴台账四者必须能互相对上，任何一笔差错都能用 SQL 定位到具体行。
2. **可回溯**：每个状态变更都有轨迹；计费依据（规则版本）随行保存，一年后仍能复算当时的补贴金额。
3. **可分区**：轨迹类与事件类数据的增长主要来自时间维度，按月分区后单分区可控，历史数据可整分区归档。
4. **可演进**：业务码与物理主键分离，业务码规则变化不影响外键与索引。
5. **可测试**：设计文档中的每条约束都能用一条 SQL 验证，且被自动化测试覆盖。

### 1.3 范围界定

**在范围内**：老人档案、家属关系、住址网格、能力评估、设备与事件、预警、服务商与护理员、服务项目与计费规则、工单与轨迹、账单与支付、补贴台账、投诉与回访、信用与监管，共 21 张物理表。

**不在范围内**：系统用户与权限（复用框架自身的 `sys_*` 表）、消息通知队列（Redis）、文件存储（对象存储，表内只存 URL）。

### 1.4 与需求文档的对应关系

本文档是课程报告第 5 章「数据建模」的工程落地版本。对应关系如下：

| 报告章节 | 内容 | 本文档落位 |
|---|---|---|
| 图 5-1 上下文数据模型 | 15 个实体与联系 | §4 图 2 |
| 图 5-2 基于键的数据模型 | 业务码主键与外键 | §3.1、§4.1 |
| 图 5-3 完整属性数据模型 | 6 个核心实体属性 | §5 |
| 表 5-1 实体清单 E01—E15 | 实体定义 | §2.2、§10 |
| 表 5-2 / 5-3 属性定义 | 类型与约束 | §5、§10 |
| 表 5-4 实体—存储—物理表映射 D1—D12 | 逻辑存储到物理表 | §2.2 |
| 附录 B DDL 摘要 | 建表语句片段 | `sql/01_schema.sql` 全文 |

**与报告的有意偏离**：报告表 5-4 用业务码作主键（`PK elder_id`、`PK order_id`、`PK family_id`、`PK credit_id`），`t_order_log` 甚至没有主键。实现时统一改为 `id BIGINT AUTO_INCREMENT` 作物理主键、业务码降为唯一索引。逐条对照见附录 A。

---

## 2. 总体设计

### 2.1 三域划分

21 张表按业务语义划分为三个域，域内高内聚、域间通过业务码引用：

![数据域划分与表归属](images/domain-clusters.png)

**图 1　数据域划分与表归属**

| 域 | 实体编号 | 核心问题 | 表数 |
|---|---|---|---|
| 老人域 | E01—E06 | 服务对象是谁、住在哪、身体状况如何、有哪些终端 | 8 |
| 服务域 | E07—E10 | 服务如何被订购、派给谁、做了什么、是否满意 | 6 |
| 供给与资金域 | E11—E15 | 谁有资质提供服务、钱怎么算怎么给 | 7 |

图中点线表示跨域强依赖（工单必须关联老人，账单必须关联工单），虚线表示域内引用。跨域引用一律通过业务码（`elder_id` / `order_id` 等），并建立物理外键；域外系统（如框架的 `sys_user`）不建外键，只用字符串记录操作人姓名——避免业务库与框架库在部署上强耦合。

### 2.2 实体—逻辑存储—物理表映射

沿用报告表 5-4 的 D1—D12 编号，补充实际实现后的物理主键与索引：

| 存储 | 逻辑名称 | 物理表 | 物理主键 | 业务码/唯一键 | 实体 |
|---|---|---|---|---|---|
| D1 | 老人主档 | `t_elder` | `id` | `uk_elder_id`、`uk_elder_id_card` | E01 |
| D2 | 家庭关系 | `t_family` | `id` | — | E02 |
| D3 | 空间网格 | `t_address`、`t_community` | `id` | `uk_address_id`、`uk_address_elder`、`uk_community_id` | E03 |
| D4 | 评估记录 | `t_assessment` | `id` | `uk_assess_id` | E04 |
| D5 | 设备台账 | `t_device`、`t_device_event` | `id`、`(id, event_time)` | `uk_device_id`、`uk_device_sn` | E05 |
| D6 | 预警台账 | `t_alert` | `id` | `uk_alert_id` | E06 |
| D7 | 工单主表 | `t_order` | `id` | `uk_order_id` | E07 |
| D8 | 项目目录 | `t_service_item`、`t_price_rule` | `id` | `uk_item_id`、`uk_rule_item_type` | E08 |
| D9 | 轨迹明细 | `t_order_log` | `(id, event_time)` | — | E09 |
| D10 | 投诉回访 | `t_complaint`、`t_visit` | `id` | `uk_complaint_id` | E10 |
| D11 | 供给与结算 | `t_provider`、`t_caregiver`、`t_bill`、`t_payment`、`t_subsidy` | `id` | `uk_provider_id`、`uk_provider_license`、`uk_caregiver_id`、`uk_bill_id`、`uk_bill_order` | E11、E12、E14、E15 |
| D12 | 监管与评价 | `t_supervision`、`t_credit` | `id` | `uk_credit_provider_quarter` | E13 |

### 2.3 全局统计

| 指标 | 数量 |
|---|---|
| 物理表 | 21 |
| 字段总数 | 296 |
| 主键 | 21（其中复合主键 2） |
| 外键约束 | 21 |
| 唯一键 | 19 |
| 普通索引 | 75 |
| 命名 CHECK 约束 | 17 |
| 分区表 | 2（`t_order_log`、`t_device_event`） |
| 测试数据 | 3688 行 |

---

## 3. 命名与通用约定

### 3.1 物理主键与业务码分离

**约定**：每张表都有 `id BIGINT NOT NULL AUTO_INCREMENT` 作为物理主键；有对外业务含义的编号（`elder_id`、`order_id`、`bill_id` 等）作为普通列 + 唯一索引。

**为什么偏离报告的设计**：报告原本用业务码作主键（`elder_id CHAR(12) PRIMARY KEY`）。工程实现时发现三个问题：

1. **框架不支持复合主键**。`CRUDBase.update(id)`、`delete(ids)`、`set(ids)` 的参数类型硬编码为 `int`，内部用 `_get_pk_col()` 取主键列；遇到复合主键或非整数主键时直接抛 `CustomException("暂不支持复合主键操作")`。
2. **业务码会变**。区划调整会导致 `elder_id` 前 6 位变化，若它是主键，改一个老人的编号就要级联更新 8 张表的外键。
3. **字符串主键的索引代价**。`CHAR(12)` 主键在 InnoDB 次级索引中都要存一份，21 张表乘下来是可观的存储与缓冲池占用。

**代价**：多了一次唯一索引查找。但业务码查询（按 `elder_id` 查详情）本来就是走唯一索引，与主键查询的代价在同一个数量级；而自增主键让批量分页的顺序扫描更友好。

> **报告需要同步的表述**：表 5-4 与附录 B 中「PK elder_id」「PK order_id」应理解为「业务唯一键」，物理主键统一为 `id`。

### 3.2 命名规范

| 类别 | 规范 | 示例 |
|---|---|---|
| 表名 | `t_` + 小写下划线，单数 | `t_elder`、`t_order_log` |
| 字段名 | 小写下划线 | `subsidy_amount`、`settle_date` |
| 物理主键 | 恒为 `id` | `id` |
| 业务码 | `<实体>_id` | `elder_id`、`device_id` |
| 唯一索引 | `uk_<表义>_<列>` | `uk_elder_id_card` |
| 普通索引 | `idx_<表义>_<列>` | `idx_order_elder_status_plan` |
| 外键 | `fk_<子表>_<父表义>` | `fk_order_elder` |
| 检查约束 | `ck_<表义>_<语义>` | `ck_order_status` |
| 分区 | `p<YYYYMM>`，兜底 `pmax` | `p202601`、`pmax` |

### 3.3 字段类型选择

| 用途 | 类型 | 说明 |
|---|---|---|
| 主键 | `BIGINT` | 单表可容纳 9.2×10¹⁸ 行，远超业务量 |
| 业务码 | `VARCHAR(n)` | 不用 `CHAR`：MySQL 8 中 `CHAR` 也会去掉尾部空格，语义更易出错 |
| 枚举 | `INT` + CHECK | 不用 `ENUM`：加值要 `ALTER TABLE` 重建，改值要全表扫描 |
| 金额 | `INT`（分） | 见 §8 |
| 比例 | `DECIMAL(4,2)` / `DECIMAL(5,2)` | 补贴比例 0.00—1.00，按时率 0.00—100.00 |
| 时间点 | `DATETIME(3)` | 毫秒精度，满足签到签退的时序判定 |
| 日期 | `DATE` | 评估日、建档日等只关心「哪一天」的场景 |
| 布尔 | `TINYINT(1)` | MySQL 无原生布尔 |
| 半结构化 | `JSON` | 设备事件 `payload`，不同设备类型字段不同 |
| 长文本 | `TEXT` | 仅 `t_elder.remark` 使用 |

> **`DATETIME(3)` 而非 `TIMESTAMP`**：`TIMESTAMP` 的上限是 2038-01-19，且受会话时区影响。本系统的时间戳要存到 2038 年之后（老人可能活到 100 岁以上，历史数据要永久保留），因此用 `DATETIME(3)`。

### 3.4 审计列（每张表都有）

```sql
`is_deleted`   TINYINT(1)  NOT NULL DEFAULT 0,
`created_time` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
`updated_time` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
`deleted_time` DATETIME(3) DEFAULT NULL,
```

**只有四列，没有 `created_id` / `updated_id` / `deleted_id`**。操作人信息由框架的操作日志（`sys_operation_log`）记录，业务表不再重复承担审计职责——否则每张表多三列、每个写入点都要取当前用户，而 `delete(ids)` 这类批量操作本来就是一次请求删多行，逐行记删除人没有意义。

**这一取舍有代价**：框架 `CRUDBase._supports_soft_delete` 的判定是三列齐全（`is_deleted` / `deleted_time` / `deleted_id`）。不覆写的话，`delete()` 会退化为**物理删除**，而 `_soft_delete_values()` 会往不存在的列写值导致 `ArgumentError`。因此 `EldercareCRUD` 显式覆写了这两处，详见 §9。

---

## 4. 实体关系总图

![逻辑实体关系图](images/er-overview.png)

**图 2　逻辑实体关系总图（21 张物理表）**

读图要点：

- 每个方框是一张物理表，第一行是中文名与表名，后续行依次是主键/唯一键、关键业务字段、外键。
- 颜色对应三个域：蓝=老人域，绿=服务域，橙=供给与资金域。
- 连线标注的「1 N」表示一对多，「1 1」表示一对一。
- 图中未画出审计列（每张表都有，见 §3.4），也未画出所有普通索引（见 §7）。

### 4.1 联系明细

| 父表 | 子表 | 基数 | 外键列 | 删除行为 | 业务含义 |
|---|---|---|---|---|---|
| `t_community` | `t_elder` | 1:N | `community_id` | 无外键 | 社区下有多位老人；社区数据分批导入，只做应用层校验，V38 反向对账 `elder_count` |
| `t_elder` | `t_family` | 1:N | `elder_id` | CASCADE | 老人去世后家属记录随之归档 |
| `t_elder` | `t_address` | 1:1 | `elder_id`（唯一） | CASCADE | 一位老人一个住址 |
| `t_elder` | `t_assessment` | 1:N | `elder_id` | CASCADE | 每年至少一次评估 |
| `t_elder` | `t_device` | 1:N | `elder_id` | SET NULL | 设备可回收再分配 |
| `t_elder` | `t_alert` | 1:N | `elder_id` | CASCADE | 告警归属于人 |
| `t_device` | `t_alert` | 1:N | `device_id` | SET NULL | 告警要记「哪台设备触发」，但设备报废后告警仍要留档 |
| `t_device` | `t_device_event` | 1:N | `device_id` | — | 事件流按分区写入，不建物理外键 |
| `t_elder` | `t_order` | 1:N | `elder_id` | RESTRICT | 有工单的老人不允许删除 |
| `t_service_item` | `t_order` | 1:N | `item_id` | RESTRICT | 已用项目不允许下架删除 |
| `t_service_item` | `t_price_rule` | 1:N | `item_id` | CASCADE | 项目删除则规则失效 |
| `t_provider` | `t_order` | 1:N | `provider_id` | SET NULL | 服务商退出后历史工单仍保留 |
| `t_caregiver` | `t_order` | 1:N | `caregiver_id` | SET NULL | 护理员离职同上 |
| `t_order` | `t_order_log` | 1:N | `order_id` | — | 轨迹按分区写入，不建物理外键 |
| `t_order` | `t_bill` | 1:1 | `order_id`（唯一） | CASCADE | 一单一账 |
| `t_order` | `t_complaint` | 1:N | `order_id` | SET NULL | 投诉可针对具体工单，也可针对服务商 |
| `t_order` | `t_visit` | 1:N | `order_id` | CASCADE | 一单可多次回访 |
| `t_provider` | `t_caregiver` | 1:N | `provider_id` | CASCADE | 护理员挂靠服务商 |
| `t_provider` | `t_credit` | 1:N | `provider_id` | CASCADE | 每季度一条信用记录 |
| `t_provider` | `t_supervision` | 1:N | `provider_id` | CASCADE | 现场检查记录 |
| `t_bill` | `t_payment` | 1:N | `bill_id` | CASCADE | 一张账单可能多次支付（部分支付、补付、退费） |
| `t_elder` | `t_subsidy` | 1:N | `elder_id` | CASCADE | 按人按月按类型 |
| `t_order` | `t_subsidy` | 1:N | `order_id` | SET NULL | 补贴可只针对人（不关联工单），如高龄津贴 |

**为什么两张分区表不建物理外键**：MySQL 8.0 的分区表**不支持外键**（`InnoDB` 限制）。这是设计上必须接受的取舍：分区带来的是可维护性（整分区归档、裁剪扫描），代价是 `t_order_log` 与 `t_device_event` 的引用完整性只能由应用层与验证脚本保证。§12 的 V19、V23 两条检查就是补这个洞。

### 4.2 主要的反范式设计

| 位置 | 冗余内容 | 收益 | 代价 | 兜底 |
|---|---|---|---|---|
| `t_order` 同时存 `item_id` / `provider_id` / `caregiver_id` | 派单时的服务项与人员 | 查询工单列表不用连三张表 | 派单变更需同步更新 | 派单是一个明确的状态变更点，同步更新可控 |
| `t_order.amount` 三列金额 | 计费结果 | 对账直接算，不必重跑规则 | 规则改版后历史金额需冻结 | `rule_version` 随行保存，可复算验证 |
| `t_community.elder_count` | 在册老人数 | 首页统计不用 `COUNT(*)` | 需在老人增删时维护 | 验证脚本 V38 会对账，失准时告警 |
| `t_bill` 冗余 `elder_id` | 账单归属人 | 按老人查账单不用连工单 | 同上 | 账单生成时从工单一并带出 |

---

## 5. 核心表结构详解

### 5.1 `t_elder` 老人主档（D1 / E01）

```sql
CREATE TABLE `t_elder` (
  `elder_id`        VARCHAR(12)  NOT NULL COMMENT '老人ID：区划 6 位 + 序号 6 位',
  `name`            VARCHAR(20)  NOT NULL COMMENT '姓名',
  `gender`          VARCHAR(1)   NOT NULL COMMENT '性别(M:男 F:女)',
  `birth_date`      DATE         NOT NULL COMMENT '出生日期',
  `id_card`         VARCHAR(18)  NOT NULL COMMENT '身份证号；加密存储，界面脱敏',
  `phone`           VARCHAR(20)  DEFAULT NULL COMMENT '联系电话',
  `ability_level`   INT          NOT NULL DEFAULT 0 COMMENT '能力等级(0:自理 1:轻度失能 2:中度失能 3:重度失能)',
  `subsidy_type`    INT          NOT NULL DEFAULT 0 COMMENT '补贴类型(0:无 1:高龄 2:失能护理 3:政府购买服务)',
  `living_arrange`  INT          NOT NULL DEFAULT 0 COMMENT '居住安排(0:独居 1:与配偶同住 2:与子女同住 3:子女异地 4:机构居住)',
  `main_supporter`  INT          NOT NULL DEFAULT 0 COMMENT '主要赡养人(0:子女 1:配偶 2:社会供养)',
  `community_id`    VARCHAR(12)  DEFAULT NULL COMMENT '所属社区ID',
  `service_status`  INT          NOT NULL DEFAULT 0 COMMENT '服务状态(0:待建档 1:在服务 2:暂停 3:终止)',
  `archive_date`    DATE         DEFAULT NULL COMMENT '建档日期',
  `remark`          TEXT         DEFAULT NULL COMMENT '备注',
  `id`              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`      TINYINT(1)   NOT NULL DEFAULT 0,
  `created_time`    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_time`    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  `deleted_time`    DATETIME(3)  DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_elder_id` (`elder_id`),
  UNIQUE KEY `uk_elder_id_card` (`id_card`),
  KEY `idx_elder_community`  (`community_id`),
  KEY `idx_elder_ability`    (`ability_level`),
  KEY `idx_elder_status`     (`service_status`),
  KEY `idx_elder_is_deleted` (`is_deleted`),
  KEY `idx_elder_created`    (`created_time`),
  CONSTRAINT `ck_elder_ability` CHECK (`ability_level` BETWEEN 0 AND 3),
  CONSTRAINT `ck_elder_gender`  CHECK (`gender` IN ('M', 'F'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='老人主档表';
```

**设计说明**

1. **`ability_level` 与 `subsidy_type` 分离**。前者来自 ADL/IADL 量表，由评估医生给出；后者是政策身份，由民政部门核定。两者会不一致（例如重度失能但未申请补贴），合并会导致「补贴类型不可人工调整」或「能力等级被政策覆盖」二选一。
2. **`living_arrange` 用 5 值而非布尔「是否独居」**。报告 §1.3.5 引用孟艳春（2011）的判断——养老模式性质由主要供养者决定——所以必须同时记录「住哪」与「谁供养」。`living_arrange` 回答前者，`main_supporter` 回答后者，两列组合才能支持「独居且社会供养 = 最高风险」这类筛选。
3. **`id_card` 唯一但需加密**。生产环境应存 AES 密文 + 独立的哈希列用于查重；当前实现存明文，是课程环境的简化，已在字段注释中标注。界面一律脱敏显示（前 6 后 4 保留）。
4. **`community_id` 不建物理外键**。社区是行政区划概念，可能先有老人后有社区表（街道数据分批导入），建外键会让导入顺序变得脆弱。改为应用层校验 + V38 反向对账 `t_community.elder_count`（社区统计与实际在册数不符即报警）。

### 5.2 `t_order` 服务工单（D7 / E07）

```sql
CREATE TABLE `t_order` (
  `order_id`       VARCHAR(16)  NOT NULL COMMENT '工单ID（日期 8 位 + 序号 8 位）',
  `elder_id`       VARCHAR(12)  NOT NULL COMMENT '老人ID',
  `item_id`        VARCHAR(8)   NOT NULL COMMENT '服务项目ID',
  `provider_id`    VARCHAR(10)  DEFAULT NULL COMMENT '服务商ID',
  `caregiver_id`   VARCHAR(10)  DEFAULT NULL COMMENT '护理员ID',
  `plan_time`      DATETIME(3)  NOT NULL COMMENT '计划服务时间',
  `start_time`     DATETIME(3)  DEFAULT NULL COMMENT '签到时间',
  `end_time`       DATETIME(3)  DEFAULT NULL COMMENT '签退时间',
  `status`         INT          NOT NULL DEFAULT 0 COMMENT '状态(0:待派 1:已派 2:已接 3:服务中 4:完成 5:已结算 9:取消)',
  `amount`         INT          NOT NULL DEFAULT 0 COMMENT '工单总额（分）',
  `subsidy_amount` INT          NOT NULL DEFAULT 0 COMMENT '补贴金额（分）',
  `self_amount`    INT          NOT NULL DEFAULT 0 COMMENT '自费金额（分）',
  `rule_version`   VARCHAR(12)  DEFAULT NULL COMMENT '计费规则版本',
  `source`         INT          NOT NULL DEFAULT 1 COMMENT '来源(1:小程序 2:电话 3:网格员代办 4:一键呼叫)',
  `creator`        VARCHAR(20)  DEFAULT NULL COMMENT '受理人',
  `cancel_reason`  VARCHAR(100) DEFAULT NULL COMMENT '取消原因',
  `id`             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  -- 审计列略
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_order_id` (`order_id`),
  KEY `idx_order_elder_status_plan` (`elder_id`, `status`, `plan_time`),
  KEY `idx_order_provider`    (`provider_id`),
  KEY `idx_order_caregiver`   (`caregiver_id`),
  KEY `idx_order_plan_time`   (`plan_time`),
  KEY `idx_order_is_deleted`  (`is_deleted`),
  KEY `idx_order_created`     (`created_time`),
  CONSTRAINT `ck_order_status` CHECK (`status` IN (0, 1, 2, 3, 4, 5, 9)),
  CONSTRAINT `ck_order_amount` CHECK (`amount` = `subsidy_amount` + `self_amount`),
  CONSTRAINT `fk_order_elder`     FOREIGN KEY (`elder_id`)     REFERENCES `t_elder` (`elder_id`)         ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_order_item`      FOREIGN KEY (`item_id`)      REFERENCES `t_service_item` (`item_id`)   ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_order_provider`  FOREIGN KEY (`provider_id`)  REFERENCES `t_provider` (`provider_id`)   ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_order_caregiver` FOREIGN KEY (`caregiver_id`) REFERENCES `t_caregiver` (`caregiver_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='服务工单表';
```

**设计说明**

1. **`ck_order_amount` 在库层强制金额勾稽**。这是本设计最重要的一条约束：任何写入路径（应用、脚本、手工修数）都必须满足 `amount = subsidy_amount + self_amount`。在应用层校验之外再加一道库层约束，因为对账问题往往出在「绕过应用的批处理」上。
2. **`status` 用 7 值而非连续编号**。`0-5` 是正常流转，`9` 是终态取消。跳号不是随意：状态值会出现在报表、导出、前端字典里，留一个空档提醒「这不是连续的阶段编号，而是枚举值」。
3. **`provider_id` / `caregiver_id` 可空但受状态约束**。待派单（`status=0`）时两者为空是合法的；一旦进入已派（`status≥1`）就必须非空。这条跨列约束无法用单列 `CHECK` 表达（MySQL 8 的 `CHECK` 可以引用同表多列，但需要写成 `CHECK (status < 1 OR provider_id IS NOT NULL)`；本项目选择放在应用层，由验证脚本 V13 兜底，避免 `CHECK` 与状态流转顺序耦合）。
4. **`rule_version` 是审计锚点**。工单金额一旦生成就不应随规则改版而变化。存下计价时的规则版本，一年后可以拿 `t_price_rule` 里的历史行复算，判断这笔补贴算得对不对。
5. **`idx_order_elder_status_plan` 的列序**。最高频查询是「某老人的进行中工单按计划时间排」——`elder_id` 等值 + `status` 等值 + `plan_time` 范围，正好是这条索引的前缀顺序。

### 5.3 `t_bill` 账单与 `t_payment` 支付流水（D11 / E15）

![金额勾稽与结算链路](images/money-flow.png)

**图 3　金额勾稽与结算链路**

账单承接工单的金额，支付流水记录实际收款，补贴台账记录财政出资。三者与工单构成「一单 → 一账 → 多流水 + 多补贴」的结构：

| 环节 | 表 | 金额字段 | 勾稽规则 | 验证编号 |
|---|---|---|---|---|
| 计价 | `t_order` | `amount` = `subsidy_amount` + `self_amount` | 库层 CHECK | V01 |
| 出账 | `t_bill` | `total_amt` = `subsidy_amt` + `self_amt` | 库层 CHECK | V02 |
| 对账 | `t_bill` vs `t_order` | 三个金额逐项相等 | 应用层 + 脚本 | V03 |
| 收款 | `t_payment` | `pay_amt` ≤ `bill.self_amt` | 应用层 | V04 |
| 财政 | `t_subsidy` | `amount` = `order.subsidy_amount` | 应用层 | V05 |

**为什么 `t_bill.order_id` 是唯一键而不是主键**：一单一账是业务规则，用唯一键表达比用主键表达更灵活——将来若引入「补账」「红冲」需要一张工单对应多张账单时，只需把唯一键改成普通索引并加账单类型列，不必改主键结构。

### 5.4 `t_subsidy` 补贴台账（D11 / E14）

```sql
CREATE TABLE `t_subsidy` (
  `elder_id`      VARCHAR(12) NOT NULL COMMENT '老人ID',
  `order_id`      VARCHAR(16) DEFAULT NULL COMMENT '关联工单ID（高龄津贴等不关联工单）',
  `subsidy_type`  INT         NOT NULL DEFAULT 1 COMMENT '补贴类型(1:高龄 2:失能护理 3:政府购买服务)',
  `subsidy_month` VARCHAR(7)  NOT NULL COMMENT '补贴月份(YYYY-MM)',
  `amount`        INT         NOT NULL DEFAULT 0 COMMENT '补贴金额（分）',
  `audit_status`  INT         NOT NULL DEFAULT 0 COMMENT '审核状态(0:待审 1:通过 2:驳回)',
  `auditor`       VARCHAR(20) DEFAULT NULL COMMENT '审核人',
  `audit_time`    DATETIME(3) DEFAULT NULL COMMENT '审核时间',
  ...
  KEY `idx_subsidy_elder_month` (`elder_id`, `subsidy_month`),
  KEY `idx_subsidy_order`       (`order_id`),
  CONSTRAINT `fk_subsidy_elder` FOREIGN KEY (`elder_id`) REFERENCES `t_elder` (`elder_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_subsidy_order` FOREIGN KEY (`order_id`) REFERENCES `t_order` (`order_id`) ON DELETE SET NULL ON UPDATE CASCADE
);
```

**设计说明**

1. **`subsidy_month` 存 `'YYYY-MM'` 字符串而非 `DATE`**。补贴的业务粒度是「哪个月」，不是「哪一天」。用 `DATE` 必须约定「一律存当月 1 日」，这个约定迟早会被破。字符串 `'2026-01'` 定长 7、可直接比较、可读性最好。
2. **`order_id` 可空**。高龄津贴、护理补贴是按月发放的资格性补贴，不挂具体工单；失能护理补贴按次结算，才关联 `order_id`。用可空外键区分两类。
3. **「人 + 月 + 类型」的唯一性没有建库层唯一键**。因为失能护理补贴在同一月内可能有多笔（每次服务各一笔），只有资格性补贴才唯一。这条业务规则放在应用层，用 `(elder_id, subsidy_type, subsidy_month)` 查询后再判断语义。

### 5.5 两张分区表

`t_order_log`（工单轨迹）与 `t_device_event`（设备事件）都是**仅追加、按时间查询、历史只读**的数据，是典型的分区场景：

```sql
CREATE TABLE `t_order_log` (
  `order_id`    VARCHAR(16) NOT NULL COMMENT '工单ID',
  `event_time`  DATETIME(3) NOT NULL COMMENT '事件时间',
  `event_type`  INT         NOT NULL COMMENT '事件类型(1:创建 2:派单 3:接单 4:签到 5:签退 6:完成 7:取消 8:改派)',
  `operator`    VARCHAR(20) DEFAULT NULL COMMENT '操作人',
  `from_status` INT         DEFAULT NULL COMMENT '变更前状态',
  `to_status`   INT         DEFAULT NULL COMMENT '变更后状态',
  `lng`         FLOAT       DEFAULT NULL COMMENT '签到经度',
  `lat`         FLOAT       DEFAULT NULL COMMENT '签到纬度',
  `photo_url`   VARCHAR(255) DEFAULT NULL COMMENT '现场照片URL',
  `remark`      VARCHAR(255) DEFAULT NULL COMMENT '备注',
  `id`          BIGINT      NOT NULL AUTO_INCREMENT,
  -- 审计列略
  PRIMARY KEY (`id`, `event_time`),
  KEY `idx_orderlog_order_time` (`order_id`, `event_time`),
  KEY `idx_orderlog_is_deleted` (`is_deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='工单轨迹表（D9，按月分区）'
PARTITION BY RANGE COLUMNS(`event_time`) (
  PARTITION p202511 VALUES LESS THAN ('2025-12-01'),
  PARTITION p202512 VALUES LESS THAN ('2026-01-01'),
  PARTITION p202601 VALUES LESS THAN ('2026-02-01'),
  PARTITION p202602 VALUES LESS THAN ('2026-03-01'),
  PARTITION p202603 VALUES LESS THAN ('2026-04-01'),
  PARTITION p202604 VALUES LESS THAN ('2026-05-01'),
  PARTITION pmax    VALUES LESS THAN (MAXVALUE)
);
```

![分区策略与访问路径](images/partition.png)

**图 4　分区策略与访问路径**

**分区设计的四条硬约束**（都是 MySQL 8.0 的规则，试错成本很高）：

1. **主键必须包含分区列**。分区表的每个唯一键（含主键）都必须包含分区列，否则建表报 `ER_UNIQUE_KEY_NEED_ALL_FIELDS_IN_PART_FUNC`。所以主键写成 `(id, event_time)`，而不是 `(id)`。
2. **唯一索引同理**。这意味着分区表上无法建立「跨分区的业务码唯一键」。幸运的是这两张表都没有业务码——`t_order_log` 的定位靠 `(order_id, event_time)` 复合索引，`t_device_event` 靠 `(device_id, event_time)`。
3. **必须有 `MAXVALUE` 兜底分区**。否则时间一旦超出预建范围，插入直接失败。`pmax` 承担这个职责，验证脚本 V41/V42 会在有数据落进 `pmax` 时报警——这意味着该扩容了。
4. **分区裁剪依赖查询条件包含分区列**。`WHERE event_time BETWEEN ? AND ?` 只打开命中分区，`EXPLAIN` 的 `partitions` 列会显示实际扫描的分区。集成测试 `test_partition_pruning_via_explain` 断言查 2026-01 时只扫 `p202601`。

**为什么不用 `t_order_log` 的 `created_time` 分区**：业务查询的时间语义是「事件发生时间」而非「入库时间」。补录、延迟上报会让两者相差数天甚至数月，用 `created_time` 分区会导致按事件时间查询时扫全部分区。

---

## 6. 状态机与勾稽规则

![工单状态机](images/order-state.png)

**图 5　工单状态机**

### 6.1 状态定义

| 值 | 名称 | 进入条件 | 允许的下一步 | 关联数据 |
|---|---|---|---|---|
| 0 | 待派 | 受理成功（小程序/电话/代办/一键呼叫） | 1、9 | 无轨迹以外的附属数据 |
| 1 | 已派 | 指派服务商与护理员 | 2、9 | `provider_id`、`caregiver_id` 必须非空 |
| 2 | 已接 | 护理员确认接单 | 3、9 | — |
| 3 | 服务中 | 签到（`event_type=4`） | 4、9 | `start_time` 必填，轨迹必有签到记录 |
| 4 | 完成 | 签退（`event_type=5`） | 5 | `end_time` 必填，轨迹必有签退记录 |
| 5 | 已结算 | 账单已支付（`pay_status=1`） | 终态 | 必须存在 `t_bill` 且已付 |
| 9 | 取消 | 任一阶段撤单/拒单/爽约/异常中断 | 终态 | `cancel_reason` 必填 |

### 6.2 状态与数据的一致性约束

状态机不只是「允许的流转」，还要保证**状态值与其他表的数据相符**。以下 6 条不变量由 `sql/03_verify.sql` 自动检查：

| 编号 | 不变量 | 违反后果 | SQL 逻辑 |
|---|---|---|---|
| V07 | 已结算工单必须有账单 | 财政错付无凭证 | `LEFT JOIN t_bill ... WHERE o.status=5 AND b.id IS NULL` |
| V08 | 未完成工单不得有账单 | 提前出账，账实不符 | `JOIN t_bill ... WHERE o.status NOT IN (4,5)` |
| V09 | 已付账单必须有成功支付流水 | 收到钱但没有流水，无法对账 | `LEFT JOIN t_payment ... WHERE p.id IS NULL` |
| V10 | 已结算工单的账单必须已付 | 未收钱却标记已结算 | `WHERE o.status=5 AND b.pay_status<>1` |
| V11 | 服务中及以上必须有签到轨迹 | 无法举证服务真实发生 | `NOT EXISTS (... event_type=4)` |
| V12 | 完成及以上必须有签退轨迹 | 无法计算服务时长 | `NOT EXISTS (... event_type=5)` |

> 这 6 条之所以值得单独列出，因为它们是「状态机被绕过」时的典型表现：应用层跳过某一步直接改状态，数据库不会报错，但数据从此不可信。把它们写成可执行的检查，是让数据模型可验证的关键。

---

## 7. 索引与分区策略

### 7.1 索引设计原则

1. **每个外键列都有索引**。InnoDB 在删除/更新父行时要检查子行，没有索引会锁全表。21 个外键约束对应的列全部建了索引（部分与业务索引合并，如 `idx_order_elder_status_plan` 的前缀 `elder_id`）。
2. **每张表都有 `idx_<表>_is_deleted`**。软删除意味着每条查询都带 `is_deleted = 0`，这个条件的选择性低但出现频率 100%。单列索引让优化器可以选择「索引扫描 + 回表」而不是全表扫描。
3. **复合索引按「等值 → 范围」排序**。`idx_order_elder_status_plan (elder_id, status, plan_time)`：前两列等值，第三列范围，符合最左前缀且范围列在最后。
4. **不为低基数列单独建索引**。`gender`、`is_deleted` 这类 2 值列单独建索引没有意义（除了软删除列，理由见第 2 条）。

### 7.2 关键索引清单

| 表 | 索引 | 支撑的查询 |
|---|---|---|
| `t_elder` | `uk_elder_id_card` | 按身份证查重（建档时最高频） |
| `t_elder` | `idx_elder_community` | 社区老人列表 |
| `t_assessment` | `idx_assess_elder_date (elder_id, assess_date)` | 某老人的评估历史 |
| `t_assessment` | `idx_assess_next_date` | 复评到期提醒（每日批处理扫这张索引） |
| `t_device_event` | `idx_devevent_device_time (device_id, event_time)` | 设备事件回放 |
| `t_alert` | `idx_alert_elder_time (elder_id, trigger_time)` | 老人告警时间线 |
| `t_order` | `idx_order_elder_status_plan` | 老人进行中工单 |
| `t_order` | `idx_order_plan_time` | 调度台按时间排班 |
| `t_order_log` | `idx_orderlog_order_time` | 单工单轨迹回放 |
| `t_bill` | `uk_bill_order` | 一单一账的唯一性 + 按工单查账单 |
| `t_payment` | `idx_payment_trade` | 按第三方交易号对账 |
| `t_credit` | `idx_credit_quarter_rank (quarter, rank_no)` | 季度信用排名榜 |
| `t_subsidy` | `idx_subsidy_elder_month` | 老人月度补贴流水 |

### 7.3 唯一键清单

| 表 | 唯一键 | 语义 |
|---|---|---|
| `t_community` | `community_id` | 社区编号 |
| `t_elder` | `elder_id`、`id_card` | 老人编号、身份证号 |
| `t_address` | `address_id`、`elder_id` | 住址编号、一人一址 |
| `t_assessment` | `assess_id` | 评估流水号 |
| `t_device` | `device_id`、`device_sn` | 设备编号、出厂序列号 |
| `t_alert` | `alert_id` | 告警编号 |
| `t_provider` | `provider_id`、`license_no` | 服务商编号、资质编号 |
| `t_caregiver` | `caregiver_id` | 护理员编号 |
| `t_service_item` | `item_id` | 项目编号 |
| `t_price_rule` | `(rule_version, item_id, subsidy_type)` | 同一版本下项目+补贴类型唯一 |
| `t_order` | `order_id` | 工单编号 |
| `t_bill` | `bill_id`、`order_id` | 账单编号、一单一账 |
| `t_complaint` | `complaint_id` | 投诉编号 |
| `t_credit` | `(provider_id, quarter)` | 服务商季度唯一 |

**唯一键的粒度选择**：`t_price_rule` 用三列联合唯一，因为计费规则的业务主键天然是「版本 + 项目 + 补贴类型」——同一项目对不同补贴类型有不同的价格与比例，缺一列都不唯一。这也意味着它没有单列业务码，`detail-by-code` 接口对它不适用（路由层已按 `code_field="id"` 处理，不暴露该接口）。

---

## 8. 金额与精度的处理

### 8.1 全部用整数「分」

**规则**：所有金额列类型为 `INT`，单位是分。字段注释一律标注「（分）」。

**为什么不用 `DECIMAL(10,2)` 或 `FLOAT`**：

| 方案 | 问题 |
|---|---|
| `FLOAT` / `DOUBLE` | 二进制浮点无法精确表示 0.1，18.00 × 0.6 得到 10.800000000000001 |
| `DECIMAL(10,2)` | 存储精确，但与比例相乘时仍要指定舍入模式；不同数据库/驱动的舍入默认值不同 |
| `INT`（分） | 加减法天然精确，勾稽条件可以写成 `=` 而不是 `ABS(a-b) < 0.01` |

**关键收益**：`ck_order_amount CHECK (amount = subsidy_amount + self_amount)` 这条约束才敢用严格等于。用浮点或小数，这条约束要么误报要么形同虚设。

### 8.2 比例字段的处理

`subsidy_ratio` 用 `DECIMAL(4,2)` 存 0.00—1.00，`on_time_rate` 用 `DECIMAL(5,2)` 存 0.00—100.00。比例本身不参与金额存储，只在**计算时**使用：

```python
# 计价时一次性完成，结果落库为整数
total = item.price                      # 已是分
subsidy = round(total * ratio)          # round 后立刻转 int
self_amt = total - subsidy              # 用减法保证勾稽
```

**注意最后一行**：自费金额用「总额 - 补贴」算出，而不是「总额 × (1 - 比例)」。后者在四舍五入后可能与前者差 1 分，破坏勾稽。这条规则在所有计价路径上都适用。

### 8.3 展示层的换算

金额在 API 输出时**仍以分返回**，由前端除以 100 显示。理由：

- 服务端若返回元（小数），JSON 序列化会引入浮点，前端再加总会得到 0.30000000000000004 这类结果。
- 服务端若返回格式化字符串（"18.00"），前端无法直接参与计算。
- 分是唯一的「精确整数」表示，前端 `/ 100` 是确定性的。

---

## 9. 软删除与审计

![软删除与审计列的读写路径](images/soft-delete.png)

**图 6　软删除与审计列的读写路径**

### 9.1 两列软删除与框架的适配

框架 `CRUDBase._supports_soft_delete` 的实现是：

```python
return all(hasattr(self.model, attr) for attr in ("is_deleted", "deleted_time", "deleted_id"))
```

**三列齐全才走软删除路径**，而本域只有前两列（不记 `deleted_id`，理由见 §3.4）。若直接继承框架基类：

- `delete(ids)` 判定为「不支持软删除」→ **执行物理 DELETE**，数据真的没了；
- `_soft_delete_values()` 若被调用 → 返回含 `deleted_id` 的字典 → 写入不存在的列 → `ArgumentError`。

因此 `EldercareCRUD` 显式覆写：

```python
class EldercareCRUD(CRUDBase[ModelT, CreateT, UpdateT]):
    @property
    def _supports_soft_delete(self) -> bool:
        # 本域只要 is_deleted + deleted_time 两列即可
        return all(hasattr(self.model, attr) for attr in ("is_deleted", "deleted_time"))

    def _soft_delete_values(self) -> dict[str, Any]:
        return {"is_deleted": True, "deleted_time": datetime.now(UTC)}
```

这两处覆写由 `tests/eldercare/test_crud_behavior.py::test_delete_is_soft_not_physical` 钉住——测试会先删除再直接 `SELECT COUNT(*)`，断言物理行仍在而 `crud.get()` 返回 `None`。

### 9.2 读写路径的行为约定

| 操作 | `is_deleted` | `deleted_time` | 其他 |
|---|---|---|---|
| `create` | 0 | NULL | `created_time = updated_time = NOW(3)` |
| `update` | 不变 | 不变 | `updated_time = NOW(3)`；只写 `exclude_unset` 的键 |
| `delete(ids)` | 1 | `NOW(3)` | 物理行保留；重复删除不刷新 `deleted_time` |
| `restore(ids)` | 0 | NULL | 回到可用状态 |
| `get` / `get_list` / `page` / `count` | 过滤 `= 0` | — | 统一在 `_build_conditions` 里加条件 |
| `exists_code` | 过滤 `= 0` | — | 否则删掉的编号会永久占位 |

**重复删除的幂等性**：对已删除的行再执行 `delete` 不报错也不改 `deleted_time`。这保证「用户连点两次删除」不会因为第二次找不到行而报 404。

### 9.3 软删除的代价与边界

软删除不是免费的，明确的边界如下：

| 问题 | 处理方式 |
|---|---|
| 唯一键冲突（删掉的编号无法复用） | 业务上要求编号永不复用——`elder_id`、`order_id` 都是终身唯一的档案号 |
| 表持续膨胀 | 分区表按时间整分区归档；非分区表由年度归档作业搬去历史库 |
| 查询忘记加过滤条件 | 统一在 `CRUDBase._build_conditions` 加，Controller/Service 不手写 SQL |
| 统计口径混淆 | 所有统计走 `crud.count()`，不写裸 SQL |

---

## 10. 数据字典（全表）

### 10.1 老人域

#### `t_community` 社区网格表（D3 / E03）

| 字段 | 类型 | 空 | 默认 | 说明 |
|---|---|---|---|---|
| `id` | BIGINT | 否 | 自增 | 主键 |
| `community_id` | VARCHAR(12) | 否 | — | 社区ID（UK）：区划 6 位 + 社区 6 位 |
| `community_name` | VARCHAR(64) | 否 | — | 社区名称 |
| `street_code` | VARCHAR(9) | 否 | — | 所属街道行政区划码 |
| `grid_code` | VARCHAR(16) | 否 | — | 网格编号 |
| `lng` / `lat` | FLOAT | 是 | NULL | 中心点经纬度 |
| `elder_count` | INT | 否 | 0 | 在册老人数（冗余统计，V38 对账） |
| `status` | INT | 否 | 0 | 0 启用 / 1 停用 |
| 审计四列 | — | — | — | 见 §3.4 |

#### `t_elder` 老人主档表（D1 / E01）

见 §5.1 完整 DDL。

#### `t_family` 家属监护人表（D2 / E02）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `elder_id` | VARCHAR(12) | 否 | FK → `t_elder.elder_id` |
| `name` | VARCHAR(20) | 否 | 家属姓名 |
| `relation` | INT | 否 | 0 子女 / 1 配偶 / 2 其他亲属 / 3 监护人 / 4 邻里 |
| `phone` | VARCHAR(20) | 否 | 联系电话（紧急联系人必须可打通） |
| `is_guardian` | INT | 否 | 是否法定监护人（0/1） |
| `is_emergency` | INT | 否 | 是否紧急联系人（0/1） |
| `address` | VARCHAR(128) | 是 | 家属住址 |

> **`is_guardian` 与 `is_emergency` 分两列**：监护人承担法律与决策责任，紧急联系人是告警时的第一通报对象，两者常常不是同一个人（例如监护人是异地子女，紧急联系人是邻居）。

#### `t_address` 住址网格表（D3 / E03）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `address_id` | VARCHAR(14) | 否 | 住址编号（UK） |
| `elder_id` | VARCHAR(12) | 否 | FK → `t_elder`，**UK，一人一址** |
| `community_id` | VARCHAR(12) | 否 | 所属社区 |
| `grid_code` | VARCHAR(16) | 否 | 网格编号 |
| `building` / `unit_no` / `room_no` | VARCHAR(32/16/16) | 是 | 楼栋 / 单元 / 门牌 |
| `lng` / `lat` | FLOAT | 是 | 精确到户的经纬度，用于导航与签到定位校验 |

#### `t_assessment` 能力评估表（D4 / E04）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `assess_id` | VARCHAR(14) | 否 | 评估流水号（UK）：区划 + 年度 + 序号 |
| `elder_id` | VARCHAR(12) | 否 | FK → `t_elder` |
| `assess_date` | DATE | 否 | 评估日期 |
| `next_date` | DATE | 是 | 复评到期日（到期前 30 天生成待办） |
| `adl_score` / `iadl_score` | INT | 否 | ADL / IADL 量表原始分 |
| `level` | INT | 否 | 0—3，与 `elder.ability_level` 同步 |
| `assessor` / `assess_org` | VARCHAR(20/64) | 否/是 | 评估员 / 评估机构 |
| `status` | INT | 否 | 0 草稿 / 1 待复核 / 2 已公示 / 3 已确认 / 9 作废 |

> **保留原始分而非只存等级**：等级是「原始分 → 区间映射」的结果，映射表会随政策调整。保留 ADL/IADL 原始分，政策变化时可以重新映射，而不必重新组织评估。

#### `t_device` 智能设备表（D5 / E05）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `device_id` | VARCHAR(12) | 否 | 设备编号（UK） |
| `elder_id` | VARCHAR(12) | 是 | FK → `t_elder`，**可空**（库存设备未分配） |
| `device_type` | INT | 否 | 1 SOS 按钮 / 2 手环 / 3 门磁 / 4 烟感 / 5 红外 |
| `device_sn` | VARCHAR(40) | 否 | 出厂序列号（UK） |
| `vendor` | VARCHAR(64) | 是 | 厂商 |
| `install_date` | DATE | 是 | 安装日期 |
| `online_status` | INT | 否 | 0 离线 / 1 在线 |
| `last_online` | DATETIME(3) | 是 | 最后在线时间 |
| `battery` | INT | 是 | 电量百分比（CHECK 0—100） |
| `status` | INT | 否 | 0 正常 / 1 停用 / 2 报废 |

#### `t_device_event` 设备事件表（D5 / E05，分区）

见 §5.5 的分区说明。字段：`device_id`、`event_time`（分区列）、`event_type`、`payload`（JSON）。

> **`payload` 用 JSON**：不同设备类型上报的字段差异极大（手环上报心率/步数，门磁上报开合状态），为每种设备建一张表会导致「设备类型 → 表名」的运行时路由，查询与统计都要做 UNION。JSON 列让写入统一，代价是查询需要 `JSON_EXTRACT` 且无法索引——但事件数据的查询模式是「按设备+时间取一段」，payload 总是整体读出，不参与过滤。

#### `t_alert` 预警记录表（D6 / E06）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `alert_id` | VARCHAR(16) | 否 | 告警编号（UK） |
| `elder_id` | VARCHAR(12) | 否 | FK → `t_elder` |
| `device_id` | VARCHAR(12) | 是 | FK → `t_device`，**可空**（人工报警） |
| `alert_type` | INT | 否 | 1 SOS / 2 跌倒 / 3 体征异常 / 4 设备离线 |
| `alert_level` | INT | 否 | 1 一般 / 2 较重 / 3 紧急 / 4 危急（CHECK 1—4） |
| `trigger_time` | DATETIME(3) | 否 | 触发时间 |
| `resp_time` | DATETIME(3) | 是 | 响应时间 |
| `handler` / `result` | VARCHAR(20/100) | 是 | 处置人 / 处置结果 |
| `status` | INT | 否 | 0 待响应 / 1 已响应 / 2 已处置 / 3 误报 |

> **告警不存 `elder_id` 与 `device_id` 的外键级联删除**：`device_id` 用 `ON DELETE SET NULL`，设备报废后告警仍在——告警的历史价值独立于设备台账。

### 10.2 服务域

#### `t_service_item` 服务项目表（D8 / E08）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `item_id` | VARCHAR(8) | 否 | 项目编号（UK）：SI000001 |
| `item_name` | VARCHAR(64) | 否 | 项目名称 |
| `category` | INT | 否 | 1 助餐 / 2 助浴 / 3 助洁 / 4 助医 / 5 助行 / 6 助急 |
| `unit` / `duration` | VARCHAR(16) / INT | 否 | 计费单位 / 标准时长（分钟） |
| `price` | INT | 否 | 基准价（分） |
| `subsidy_ratio` | DECIMAL(4,2) | 否 | 默认补贴比例 0.00—1.00 |
| `status` | INT | 否 | 0 上架 / 1 下架 |

> **六助分类来自行业标准**：助餐、助浴、助洁、助医、助行、助急是居家养老服务的标准分类，与政策文件的服务包一一对应，便于把系统数据直接报送民政部门。

#### `t_price_rule` 计费规则表（D8 / E08）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `rule_version` | VARCHAR(12) | 否 | 规则版本号，如 PR20251101 |
| `item_id` | VARCHAR(8) | 否 | FK → `t_service_item` |
| `subsidy_type` | INT | 否 | 0 无 / 1 高龄 / 2 失能护理 / 3 政府购买服务 |
| `price` | INT | 否 | 该版本该类型的价格（分） |
| `subsidy_ratio` | DECIMAL(4,2) | 否 | 补贴比例 |
| `effective_date` / `expire_date` | DATE | 否/是 | 生效 / 失效日期 |
| `status` | INT | 否 | 0 生效 / 1 停用 |

> **规则版本化而非就地改价**：政策调价时新增一个版本，旧版本保留。工单上的 `rule_version` 指向当时使用的版本，任何时候都能复算。「就地改价」会让历史工单的金额失去依据。

#### `t_order` 服务工单表（D7 / E07）

见 §5.2 完整 DDL。

#### `t_order_log` 工单轨迹表（D9 / E09，分区）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `order_id` | VARCHAR(16) | 否 | 工单ID |
| `event_time` | DATETIME(3) | 否 | 事件时间（**分区列**） |
| `event_type` | INT | 否 | 1 创建 / 2 派单 / 3 接单 / 4 签到 / 5 签退 / 6 完成 / 7 取消 / 8 改派 |
| `operator` | VARCHAR(20) | 是 | 操作人 |
| `from_status` / `to_status` | INT | 是 | 状态变更前后 |
| `lng` / `lat` | FLOAT | 是 | 签到定位 |
| `photo_url` | VARCHAR(255) | 是 | 现场照片（对象存储 URL） |
| `remark` | VARCHAR(255) | 是 | 备注 |

> **轨迹表同时承担「状态变更日志」与「服务证据」两个职责**：签到签退既是状态流转的触发点，也是纠纷时的举证材料。合并在一张表，是因为两者的查询模式一致（按工单按时间），分开反而要 join。

#### `t_complaint` 投诉处理表（D10 / E10）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `complaint_id` | VARCHAR(16) | 否 | 投诉编号（UK） |
| `order_id` | VARCHAR(16) | 是 | FK → `t_order`，**可空**（投诉可只针对服务商） |
| `elder_id` | VARCHAR(12) | 否 | FK → `t_elder` |
| `complaint_type` | INT | 否 | 1 服务态度 / 2 服务质量 / 3 超时 / 4 收费 / 5 其他 |
| `content` | VARCHAR(500) | 否 | 投诉内容 |
| `channel` | INT | 否 | 1 电话 / 2 小程序 / 3 来访 / 4 12345 |
| `status` | INT | 否 | 0 待受理 / 1 处理中 / 2 已办结 / 3 已回退 |
| `handler` / `handle_result` / `handle_time` | — | 是 | 处理人 / 结果 / 时间 |

#### `t_visit` 回访记录表（D10 / E10）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `order_id` | VARCHAR(16) | 否 | FK → `t_order` |
| `elder_id` | VARCHAR(12) | 否 | 老人ID |
| `visit_type` | INT | 否 | 1 服务回访 / 2 投诉回访 / 3 例行关怀 |
| `visit_time` | DATETIME(3) | 否 | 回访时间 |
| `visitor` | VARCHAR(20) | 是 | 回访人 |
| `satisfaction` | INT | 是 | 1—5（CHECK） |
| `visit_result` | VARCHAR(255) | 是 | 回访结论 |

### 10.3 供给与资金域

#### `t_provider` 服务商表（D11 / E11）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `provider_id` | VARCHAR(10) | 否 | 服务商编号（UK）：P00310001 |
| `provider_name` | VARCHAR(64) | 否 | 名称 |
| `license_no` | VARCHAR(40) | 否 | 资质编号（UK） |
| `service_scope` | VARCHAR(100) | 否 | 服务范围（六助分类的组合） |
| `contact_name` / `contact_phone` / `address` | — | 是 | 联系人信息 |
| `rating` | DECIMAL(3,2) | 否 | 评级 0—5（CHECK） |
| `credit_score` | INT | 否 | 信用分 0—100（CHECK） |
| `status` | INT | 否 | 0 正常 / 1 暂停 / 2 退出 |

#### `t_caregiver` 护理员表（D11 / E12）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `caregiver_id` | VARCHAR(10) | 否 | 护理员编号（UK） |
| `provider_id` | VARCHAR(10) | 否 | FK → `t_provider` |
| `name` / `gender` / `phone` | — | 否 | 基本信息（gender 限 M/F，CHECK） |
| `cert_no` | VARCHAR(40) | 是 | 证书编号 |
| `cert_level` | INT | 否 | 1—4（CHECK） |
| `skill_tags` | VARCHAR(100) | 是 | 技能标签，逗号分隔 |
| `work_status` | INT | 否 | 0 空闲 / 1 服务中 / 2 休假 / 3 离职 |

#### `t_bill` 账单表（D11 / E15）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `bill_id` | VARCHAR(16) | 否 | 账单编号（UK），与工单号互换片段生成 |
| `order_id` | VARCHAR(16) | 否 | FK → `t_order`，**UK，一单一账** |
| `elder_id` | VARCHAR(12) | 否 | 冗余，按老人维度查账 |
| `total_amt` / `subsidy_amt` / `self_amt` | INT | 否 | 金额（分），CHECK 勾稽 |
| `pay_status` | INT | 否 | 0 未付 / 1 已付 / 2 已退 |
| `pay_time` / `pay_channel` | — | 是 | 支付时间 / 渠道 |
| `settle_date` | DATE | 是 | 结算日（日终批处理写入） |

> **`bill_id` 由 `order_id` 派生**：`bill_id = "BL" + order_id[8:] + order_id[:8]`。这样从账单号可以直接反推工单号，对账时不必查库。生成规则写在 `sql/gen_test_data.py::bill_id_of`，测试数据与生产逻辑一致。

#### `t_payment` 支付流水表（D11 / E15）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `bill_id` | VARCHAR(16) | 否 | FK → `t_bill` |
| `pay_channel` | INT | 否 | 1 微信 / 2 支付宝 / 3 现金 / 4 银行卡 |
| `pay_amt` | INT | 否 | 本次支付金额（分） |
| `trade_no` | VARCHAR(64) | 是 | 第三方交易号（对账锚点） |
| `pay_time` | DATETIME(3) | 否 | 支付时间 |
| `status` | INT | 否 | 0 待支付 / 1 成功 / 2 失败 / 3 已退款 |

> **一张账单可能有多条支付流水**：部分支付、首次失败后重试、退费后再收，都会产生多条。所以是「账单 1:N 支付」，而不是「账单 1:1 支付」。验证脚本 V04 约束「累计支付 ≤ 自费金额」（实现中简化为单笔比较，生产应改为 `SUM(pay_amt) <= bill.self_amt`）。

#### `t_subsidy` 补贴台账表（D11 / E14）

见 §5.4。

#### `t_credit` 信用记录表（D12 / E13）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `provider_id` | VARCHAR(10) | 否 | FK → `t_provider` |
| `quarter` | VARCHAR(6) | 否 | 季度，如 `2026Q1` |
| `score` | INT | 否 | 信用分 0—100（CHECK） |
| `order_count` / `complaint_count` | INT | 否 | 本季工单数 / 投诉数 |
| `on_time_rate` | DECIMAL(5,2) | 否 | 准时率 0.00—100.00 |
| `deduct_reason` | VARCHAR(255) | 是 | 扣分原因 |
| `rank_no` | INT | 是 | 本季排名 |
| UK | `(provider_id, quarter)` | | 每服务商每季度一条 |

#### `t_supervision` 监管检查表（D12 / E13）

| 字段 | 类型 | 空 | 说明 |
|---|---|---|---|
| `provider_id` | VARCHAR(10) | 否 | FK → `t_provider` |
| `check_type` | INT | 否 | 1 例行检查 / 2 专项检查 / 3 投诉核查 / 4 飞行检查 |
| `check_date` | DATE | 否 | 检查日期 |
| `inspector` | VARCHAR(20) | 否 | 检查人 |
| `result` | INT | 否 | 0 合格 / 1 基本合格 / 2 不合格 |
| `issue_desc` | VARCHAR(500) | 是 | 问题描述 |
| `rectify_date` | DATE | 是 | 整改期限 |
| `status` | INT | 否 | 0 待整改 / 1 整改中 / 2 已闭环 |

---

## 11. 测试数据设计

### 11.1 数据规模

![测试数据行数分布](images/row-counts.png)

**图 7　测试数据行数分布**

**3688 行，21 张表全部有数据**，远超「500+」的要求。分布刻意贴合真实业务的比例关系：

- `t_order_log`（1116 行）最多，因为每张工单平均 5 条轨迹（创建、派单、接单、签到、签退、完成）。这是真实的量级关系——轨迹数据永远比业务主数据大一个数量级。
- `t_order`（220）→ `t_bill`（154）：不是每张工单都会走到结算（有取消、有在途），154/220 = 70% 的转化率符合业务预期。
- `t_bill`（154）→ `t_payment`（110）：约 71% 的账单已完成支付，其余在途。
- `t_elder`（260）→ `t_family`（314）：平均每人 1.21 位家属，符合「有子女的老人通常登记 1—2 位」。其中 100 位是 2026 年新入册批次，各带 1 位监护人兼紧急联系人。
- `t_service_item` 只有 12 行：六助分类各 2 项，这是配置数据，不该多。

### 11.2 数据的真实性

生成器 `sql/gen_test_data.py` 用 `random.seed(20260101)` 固定随机序列，每次生成的 SQL 完全一致——这意味着「测试数据变了」一定是代码改了，而不是随机数变了。

2026 年新入册的 100 位老人单独走 `random.seed(20260501)` 的随机流，跑完即恢复到主随机流。这样追加批次时首批 160 位老人及其余各表的输出逐字不变，重跑生成器产生的 diff 只有新增行，评审时一眼能看出改动范围。

**真实性的关键处理**：

| 处理 | 实现 | 原因 |
|---|---|---|
| 身份证号校验位 | `id_check_digit()` 按 GB 11643-1999 计算 | 伪造的身份证号过不了前端校验，测不到真实缺陷 |
| 姓名随机组合 | 常见姓氏 × 常见名字 | 避免「张三1、张三2」这种一眼假的测试数据 |
| 时间序列合理 | 工单的轨迹时间严格递增，签到在计划时间前后 | 时间倒流的测试数据会掩盖时序 bug |
| 金额勾稽 | 每笔都满足 `amount = subsidy + self` | 否则验证脚本 V01 一开始就是红的 |
| 状态与数据一致 | 结算工单必有账单和支付流水 | 否则 V07—V12 一开始就是红的 |
| 软删除样本 | 2 条 `t_visit` + 1 条 `t_supervision` 是软删除状态 | 验证「软删除的行不参与业务查询」 |
| 分区边界样本 | 设备事件与轨迹分布在 2025-12 到 2026-04，`p202512`—`p202604` 各有数据 | 有数据的分区才有统计意义；`pmax` 必须为空（V41/V42） |

### 11.3 数据生成顺序

生成脚本严格按外键依赖排序，保证任一时刻的数据库都满足引用完整性：

```
t_community → t_elder → t_family / t_address / t_assessment
              → t_device → t_device_event → t_alert
t_provider → t_caregiver
t_service_item → t_price_rule
             → t_order → t_order_log
t_order → t_bill → t_payment
t_order → t_subsidy
t_order → t_complaint / t_visit
t_provider → t_credit / t_supervision
```

最后执行一次回填：`UPDATE t_community SET elder_count = (SELECT COUNT(*) FROM t_elder WHERE ...)`——把冗余统计列对齐，否则 V38 会报错。

---

## 12. 一致性与验证

### 12.1 三层验证体系

| 层次 | 手段 | 覆盖 | 执行时机 |
|---|---|---|---|
| 库层 | 主键 / 唯一键 / 外键 / CHECK | 结构完整性、枚举合法性、金额勾稽 | 每次写入 |
| 脚本层 | `sql/03_verify.sql` 42 条检查 | 跨表勾稽、状态机一致性、字段合法性 | 数据导入后、上线前 |
| 测试层 | `tests/eldercare/` 846 个测试 | 行为正确性（ORM、CRUD、Service、Schema、路由、HTTP 契约）+ 真库勾稽 | CI |

### 12.2 42 条验证检查的分类

`sql/03_verify.sql` 把不变量分成五组，每条都返回「违反的行数」，**期望全部为 0**：

| 组 | 编号 | 检查内容 |
|---|---|---|
| 一、金额勾稽 | V01—V06 | 工单/账单金额相加、账单与工单一致、支付不超自费、补贴与工单一致、无负数 |
| 二、状态机勾稽 | V07—V14 | 结算必有账、未完成不得有账、已付必有流水、服务中必有签到、完成必有签退、已派必有人员、状态在枚举内 |
| 三、引用完整性 | V15—V30 | 16 条孤儿记录检查（家属、住址、评估、设备、事件、告警、护理员、工单、轨迹、账单、支付、补贴、投诉、回访、信用、监管） |
| 四、唯一性与字段合法性 | V31—V40 | 身份证 18 位且唯一、老人必有住址与家属、一单一账、规则版本不重复、季度不重复、社区统计准确、性别合法、能力等级 0—3 |
| 五、分区与数据量 | V41—V42 | 无数据落入 `pmax`（表示预建分区不足） |

### 12.3 验证的执行方式

```bash
# 建库
mysql -uroot -h127.0.0.1 -P13306 -e "CREATE DATABASE IF NOT EXISTS ylms DEFAULT CHARSET utf8mb4"

# 建表 + 灌数据
mysql -uroot -h127.0.0.1 -P13306 ylms < sql/01_schema.sql
mysql -uroot -h127.0.0.1 -P13306 ylms < sql/02_test_data.sql

# 验证（期望所有 returned_rows = 0）
mysql -uroot -h127.0.0.1 -P13306 ylms < sql/03_verify.sql
```

自动化执行（推荐）：

```bash
cd src/FastapiAdmin/backend
ELDERCARE_MYSQL=1 \
ELDERCARE_MYSQL_URL=mysql+aiomysql://root@127.0.0.1:13306/ylms \
pytest tests/eldercare/test_data_integrity_mysql.py -v
```

这个测试文件会先 `DROP DATABASE` 再从零建库、灌数据，然后解析 `03_verify.sql` 的每一条检查并断言返回 0。它同时验证了三件事：DDL 能加载、数据能灌入、约束确实成立。

> **用 SQL 脚本建库时，后端必须设 `AUTO_MIGRATE = False`。** dev 环境启动会按
> 「ORM 模型 vs 物理库」做一次 autogenerate。ORM 用 `index=True` 生成的索引名是
> `ix_t_address_elder_id`，而 `01_schema.sql` 手写的是 `uk_address_elder` /
> `idx_address_*`，两边对不上，于是自动迁移会尝试 `DROP INDEX uk_address_elder`
> 再建同义的新索引——这条索引正被外键引用，MySQL 直接报
> `1553 Cannot drop index 'uk_address_elder': needed in a foreign key constraint`，
> 整个 lifespan 启动失败。同理它还会把 DDL 的
> `DEFAULT CURRENT_TIMESTAMP(3)` / `ON UPDATE` 全部 `server_default=None` 抹掉。
> 这不是 bug 而是两套建库方式的差异：ORM 建库（空库自举）走自动迁移，手写 DDL
> 建库则应以 DDL 为准。

### 12.4 验证结果

| 检查项 | 结果 |
|---|---|
| DDL 加载（MySQL 8.0.45） | 21 张表全部创建成功 |
| 测试数据加载 | 3688 行，无错误 |
| V01—V42 | **全部返回 0** |
| 分区裁剪 | `EXPLAIN` 显示 `partitions = p202601` |
| ORM 与物理库列对比 | 21 张表 296 字段，**逐列逐序完全一致** |
| 后端直连真库 | 登录成功；`/stats/overview` 老人 160 / 工单 220；区间过滤 220 → 62 → 0，单端点 400 |
| 行为测试 | 846 个测试（默认 SQLite 层 835 通过、11 跳过；11 条仅 MySQL 用例加 `ELDERCARE_MYSQL=1` 后运行） |

---

## 13. ORM 层实现映射

### 13.1 目录结构

```
app/modules/eldercare/
├── base/                    # 公共基类
│   ├── __init__.py          # EldercareBase：id + 审计四列 + JSONType
│   ├── schema.py            # EldercareOutSchema / EldercareQueryBase
│   ├── crud.py              # EldercareCRUD：覆写软删除、业务码查重
│   └── service.py           # EldercareService：CRUD 编排 + 钩子
├── gen_modules.py           # 21 个模块的规格 + 代码生成器
├── __init__.py              # ELDERCARE_ROUTERS / MODELS 注册表
├── community/               # 每个模块五件套
│   ├── model.py             # ORM 映射
│   ├── schema.py            # Create / Update / Out / Query 四件套
│   ├── crud.py              # 继承 EldercareCRUD
│   ├── service.py           # 继承 EldercareService
│   └── controller.py        # 7—8 个 REST 接口
└── ...（共 21 个模块）
```

### 13.2 数据库类型与 Python 类型的映射

| MySQL | SQLAlchemy | Python | 备注 |
|---|---|---|---|
| `BIGINT`（主键） | `BigInteger().with_variant(Integer, "sqlite")` | `int` | 见下 |
| `VARCHAR(n)` | `String(n)` | `str` | — |
| `INT` | `Integer` | `int` | — |
| `DECIMAL(p,s)` | `Numeric(p, s)` | `Decimal` | — |
| `DATE` | `Date` | `date` | — |
| `DATETIME(3)` | `DateTime` | `datetime` | — |
| `TINYINT(1)` | `Boolean` | `bool` | — |
| `JSON` | `JSONType` | `dict` / `list` | `JSONB().with_variant(JSON(), "sqlite", "mysql")` |

**主键的方言变体**：SQLite 只把 `INTEGER PRIMARY KEY` 认作 rowid 别名，`BIGINT PRIMARY KEY` 不会自动取号，导致插入时报 `NOT NULL constraint failed: t_*.id`。生产（MySQL）要 `BIGINT`，测试（SQLite）要 `INTEGER`，所以：

```python
id: Mapped[int] = mapped_column(
    BigInteger().with_variant(Integer, "sqlite"),
    primary_key=True, autoincrement=True, comment="主键ID",
)
```

一次声明、按方言分别编译，比在测试里手工塞 id 干净得多。已验证 MySQL 方言编译结果仍是 `BIGINT NOT NULL AUTO_INCREMENT`。

### 13.3 模型自动发现

框架的 `ImportUtil.find_models(MappedBase)` 会扫描所有 `model.py` / `models.py` 并自动注册。当前共发现 52 个模型，其中 21 个是本域的 `t_*` 表。这意味着**新增一个模块只需创建文件，不需要手工登记**——但路由需要，见下。

### 13.4 路由注册

`app/api/v1/routers.py` 是唯一的路由事实来源：

```python
DOMAIN_CONTROLLERS: dict[str, list[APIRouter]] = {
    "/system": [...],
    "/eldercare": ELDERCARE_ROUTERS,   # ← 21 个 CRUD router + 1 个只读统计 router
    ...
}
```

21 个模块 × 7—8 个接口，加上只读统计模块 `/eldercare/stats/*` 的 4 个接口，共 **163 个 `/eldercare/*` 路径**。这个数字由 `tests/eldercare/test_routers.py` 断言——少注册一个模块，测试立刻失败。

### 13.5 查询参数到 SQL 的翻译链

```
QuerySchema 字段的 json_schema_extra={"q": "ge"}
  ↓ search_to_dict()
(字段名, ("ge", 值))
  ↓ CRUDBase._resolve_condition()
SQL: column >= value
```

支持的操作符（与 `_resolve_condition` 的分支一一对应）：`None`（空值）、`not None`、`date`（按天）、`month`（按月）、`like`、`in`、`between`、`eq` / `==`、`ne` / `!=`、`gt` / `>`、`ge` / `>=`、`lt` / `<`、`le` / `<=`。

`test_schema_contract.py` 会检查每个 Query 模型只用了这些操作符——写错一个（比如 `"gte"`）不会报错，只是静默失效，这类错误的成本很高。

### 13.6 测试覆盖

| 测试文件 | 用例数 | 覆盖内容 |
|---|---|---|
| `test_orm_mapping.py` | 30 | 21 张表的映射、DDL 与 ORM 列序一致、审计列、软删除列、金额为 int、业务码唯一、分区列、关系双向解析 |
| `test_crud_behavior.py` | 16 | 创建/更新/软删除/恢复、编号查重、分页口径、空 `in` 条件、`None` 条件 |
| `test_service_behavior.py` | 20 | 业务码唯一性（创建/更新）、关键字检索、分页 total 与 items 同源、钩子顺序、空 ids 报错 |
| `test_service_rules.py` | 205 | 21 个模块的业务规则逐条验证：引用完整性（`Reference` + `must_get`）、状态机（工单 0→5、投诉、巡检整改）、跨表金额勾稽 |
| `test_schema_contract.py` | 255 | 21 模块 × (三件套字段一致、更新全可选、操作符合法、日期字段不用等值、**`between` 字段必须是 `list[datetime]`**、与 ORM 列对账) |
| `test_routers.py` | 182 | 22 个 router 注册、163 个路径、HTTP 方法、权限串格式、中文 summary、无业务码表不暴露接口 |
| `test_stats_service.py` | 22 | 只读统计模块：总览口径、结算分期、对账 4 项检查、报表区间边界 |
| `test_api_http.py` | 42 | HTTP 契约：统一信封、分页、查询参数翻译、CRUD 往返、状态机/补贴上限等业务规则穿透到 HTTP 层的错误码与文案、权限 403、统计接口形状 |
| `test_api_integration.py` | 63 | 21 模块 × (`/all` 信封与过滤、分页信封形状、`detail-by-code` 有/无业务码两种模块)；统计接口在真有数据的月份上的口径与时序边界 |
| `test_data_integrity_mysql.py` | 11 | 真库 DDL 加载、行数基线、42 条勾稽、分区裁剪、CHECK 约束、唯一键（仅 MySQL） |
| **合计** | **846** | 835 通过、11 跳过 |

服务层测试分成两份：`test_service_behavior.py` 测 CRUD 编排（分页口径、钩子顺序、出参组装），`test_service_rules.py` 按模块逐条测业务规则（引用完整性、状态机、金额勾稽），上游数据统一由 `factories.py` 按依赖顺序构造。`test_data_integrity_mysql.py` 的 11 条用例只在 `ELDERCARE_MYSQL=1` 时运行，默认 SQLite 层跳过这 11 条，所以 `pytest tests/eldercare` 报 835 passed、11 skipped。

`test_api_http.py` 用 `httpx.ASGITransport` 在进程内直接打 ASGI 应用（不启 uvicorn、不连 Redis），只覆盖 `get_current_user` 与 `db_getter` 两个依赖，因此它验证的是**真实的路由 → 依赖 → 服务 → 数据库整条链路**，包括 `RequestValidationError` → 422、`ValueError` → 400、`CustomException` → 业务码映射这些只有走 HTTP 才会触发的分支。

`test_api_integration.py` 的模块清单不写死：它从 `ELDERCARE_ROUTERS` 与 OpenAPI 里实际存在的 `detail-by-code/{code}` 路径反推「21 个模块、12 个有业务码、9 个没有」，新增第 22 个模块时断言会自动跟上，不会因为漏改常量而变成假绿。

前端另有一份**可选**的真实后端冒烟：`frontend/web/src/views/ylms/shared/__tests__/live-backend.spec.ts`。它默认 `describe.skip`，只在设了 `YLMS_LIVE_BASE` 时运行，直接用 `fetch` 打真后端、再把响应喂给 `adaptSnapshot`，校验的是「后端真的返回了适配层假定的那些字段」——这是 mock 单测证明不了的部分：

```bash
# 后端按 3.1 起了演示库之后
cd frontend/web
YLMS_LIVE_BASE=http://127.0.0.1:8013 npx vitest run src/views/ylms/shared/__tests__/live-backend.spec.ts
```

CI 不跑它：CI 没有灌好演示数据的库，也没有起后端。

---

## 14. 部署与运维

### 14.1 建库

SQL 脚本本身**不含 `CREATE DATABASE` / `USE`**——库名由部署环境决定（测试库叫 `ylms`，生产库可能是 `ylms_prod`），写死在脚本里反而不好用。所以先建库，再按库导入：

```bash
# 0. 建库（脚本里没有 CREATE DATABASE）
mysql -uroot -p -e "CREATE DATABASE IF NOT EXISTS ylms DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_general_ci"

# 1. 建表
mysql -uroot -p ylms < sql/01_schema.sql

# 2. 灌测试数据（仅测试环境）
mysql -uroot -p ylms < sql/02_test_data.sql

# 3. 验证
mysql -uroot -p ylms < sql/03_verify.sql
```

`01_schema.sql` 开头有 `SET FOREIGN_KEY_CHECKS = 0;`，结尾恢复为 1——建表语句按逻辑分组排列（先老人域、再服务域、最后资金域），不必严格按外键依赖排序。

### 14.2 分区滚动

当前预建到 2026-04，`pmax` 兜底。运维脚本每季度执行一次：

```sql
-- 以 2026-05 为例，把 pmax 拆出一个月分区
ALTER TABLE t_order_log
  REORGANIZE PARTITION pmax INTO (
    PARTITION p202605 VALUES LESS THAN ('2026-06-01'),
    PARTITION pmax    VALUES LESS THAN (MAXVALUE)
  );
```

验证脚本 V41/V42 会在有数据落进 `pmax` 时报警，这是「该扩容了」的信号。

**不能直接 `ADD PARTITION`**：`pmax` 已经用掉了 `MAXVALUE`，在它后面再加一个月分区会报 `ERROR 1493: VALUES LESS THAN value must be strictly increasing`。正确做法只有 `REORGANIZE PARTITION pmax`——把兜底分区一拆为二。两条语句的成败都已在 MySQL 8.0.45 上验证过。

### 14.3 历史数据归档

```sql
-- 1. 建同结构的归档表
CREATE TABLE t_order_log_archive LIKE t_order_log;

-- 2. 关键一步：CREATE TABLE ... LIKE 会连分区定义一起复制，
--    而 EXCHANGE PARTITION 要求被交换的表不带分区，必须显式去掉
ALTER TABLE t_order_log_archive REMOVE PARTITIONING;

-- 3. 交换分区（元数据操作，不逐行搬迁）
ALTER TABLE t_order_log
  EXCHANGE PARTITION p202512 WITH TABLE t_order_log_archive;

-- 4. 归档表导出后搬到冷存储或删除；分区本身还在，只是变空了
SELECT COUNT(*) FROM t_order_log PARTITION (p202512);   -- 0
SELECT COUNT(*) FROM t_order_log_archive;               -- 原来的 316 行
```

第 2 步是最容易踩的坑：少了 `REMOVE PARTITIONING`，`EXCHANGE PARTITION` 会直接报错。上面这段流程已在 `ylms-mysql-test`（MySQL 8.0.45）上实测通过并原样换回，行数未变。

`EXCHANGE PARTITION` 是分区表的核心运维价值：整月数据搬迁是元数据操作，不扫描数据行。

### 14.4 备份策略

| 对象 | 频率 | 保留 | 方式 |
|---|---|---|---|
| 全库逻辑备份 | 每日 02:00 | 30 天 | `mysqldump --single-transaction` |
| 账务表（`t_bill`/`t_payment`/`t_subsidy`） | 每小时 | 7 天 | 增量 binlog |
| 分区归档 | 每季度 | 永久 | 导出 CSV + 对象存储 |

### 14.5 监控指标

| 指标 | 阈值 | 含义 |
|---|---|---|
| V01—V06 任一非 0 | > 0 | 金额勾稽失败，立即排查 |
| V41/V42 非 0 | > 0 | 数据落入 `pmax`，需扩容分区 |
| 单分区行数 | > 500 万 | 考虑拆分粒度改为按周 |
| `t_order` 状态卡在中间态 | > 24 小时 | 派单/接单环节有阻塞 |
| `t_alert` 待处置数 | > 10 | 值班人力不足 |

---

## 附录 A　与课程报告的差异清单

本文档与课程报告第 5 章存在以下有意偏离（逐条对照报告表 5-4「主键 / 索引」列核对）。报告中对应的表述需要同步：

| 位置 | 报告原文 | 实现 | 原因 |
|---|---|---|---|
| 表 5-4（全部 D1—D12） | `PK <业务码>` | `PK id` + `UK <业务码>` | 框架 `CRUDBase` 的 `update(id: int)` / `delete(ids: list[int])` 只支持单整数主键；且业务码会因区划调整而变 |
| 表 5-4 D2 | `PK family_id` | `PK id`，**无业务码** | 家属记录没有对外编号，`family_id` 从未在任何业务流程中使用 |
| 表 5-4 D3 | `PK address_id；IDX(community, grid_code)` | `PK id`；`UK address_id`；`UK elder_id`；`IDX community_id`；`grid_code` 只存不索引 | `t_address` 与 `t_elder` 是 1:1，`elder_id` 才是真正的查询入口；`grid_code` 的查询总是与 `community_id` 同时出现，单独索引选择性差 |
| 表 5-4 D5 | `IDX(elder_id, online_status)` | `IDX(elder_id)`；`online_status` 无索引 | 设备总量 2 万台，`elder_id` 等值查询已足够；`online_status` 只有 2 值，加索引反而拖慢写入 |
| 表 5-4 D8 | `UK(item_id, subsidy_type)` | `UK(rule_version, item_id, subsidy_type)` | 规则要版本化：同一「项目 + 补贴类型」在不同版本下各有价格，缺 `rule_version` 不唯一 |
| 表 5-4 D9 | `IDX(order_id, event_time)；按月分区`（无 PK） | `PK (id, event_time)` + `IDX(order_id, event_time)` + 月分区 | MySQL 8 要求分区表的每个唯一键都包含分区列 |
| 表 5-4 D10 | `PK complaint_id` | `PK id`；`UK complaint_id`；`t_visit` 无业务码 | 同第 1 行；回访不对外暴露编号 |
| 表 5-4 D11 | `账务明细按月分区` | 仅 `t_order_log` / `t_device_event` 分区 | 账单与支付是账务主体，必须能按主键做单行更新与跨月对账；分区会限制唯一键设计，账务表更适合用索引而不是分区 |
| 表 5-4 D12 | `PK credit_id；IDX(provider_id, quarter)` | `PK id`；`UK(provider_id, quarter)` | 报告正文没有定义 `credit_id`；信用记录的业务唯一键天然是「服务商 + 季度」 |
| 附录 B | `TINYINT` 表示枚举 | `INT` | 与 ORM 的 `Integer` 一致；`TINYINT` 在 SQLAlchemy 中映射为 `SmallInteger`，类型对不上 |
| 附录 B | `CHAR(n)` | `VARCHAR(n)` | MySQL 8 的 `CHAR` 仍会裁掉尾部空格，语义容易出错 |
| 附录 B | `INT UNSIGNED` 金额 | `INT`（分） | 与 ORM 的 `Integer` 一致；红冲、退款可能出现负值，由 V06 检查而不是靠类型拦截 |
| 表 5-4 D4 / D9 保留策略 | 「保留 5 年」「热数据 3 个月」 | DDL 不实现 | 保留期属于运维策略（§14.3 归档 + §14.4 备份），不写进建表语句，避免数据导入时被误删 |

## 附录 B　文件清单

| 文件 | 行数 | 说明 |
|---|---|---|
| `sql/01_schema.sql` | 657 | 21 张表的完整 DDL + 分区 + CHECK + 外键 |
| `sql/02_test_data.sql` | 3860 行 / 640 KB | 3688 行测试数据 |
| `sql/03_verify.sql` | 195 | 42 条一致性检查 + 分区裁剪探针 + 行数统计 |
| `sql/gen_test_data.py` | 753 | 测试数据生成器（固定随机种子） |
| `docs/database/README.md` | 1232 | 本文档：数据库设计说明书 |
| `docs/database/diagrams/*.dot` | 6 个 / 539 行 | 图 1—6 的 Graphviz 源文件 |
| `docs/database/diagrams/chart_row_counts.py` | 116 | 图 7 的 matplotlib 脚本 |
| `docs/database/images/*.png` | 7 个 | 渲染后的配图 |

---

*文档结束*
