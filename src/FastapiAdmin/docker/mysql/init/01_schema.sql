-- ⚠️ 本文件由 scripts/sync-sql-to-docker.sh 从仓库根 sql/01_schema.sql 生成，请勿手改。
-- 源文件：sql/01_schema.sql（数据库设计交付物，同时被 tests/eldercare 的真库测试读取）
-- 重新生成：./scripts/sync-sql-to-docker.sh
-- =============================================================================
-- 居家养老智慧服务管理系统 —— 数据库建表脚本（MySQL 8.0+ / InnoDB / utf8mb4）
--
-- 依据：项目报告第 5 章「数据建模」
--   表 5-1  实体清单（E01—E15）
--   表 5-2  核心实体属性定义（老人、评估、工单）
--   表 5-3  核心实体属性定义（账单、服务商、预警）
--   表 5-4  实体—数据存储—物理表映射（D1—D12，21 张物理表）
--   附录 B  DDL 清单
--
-- 本文件与 ORM 层（backend/app/modules/eldercare/*/model.py）逐列对应，
-- 由 backend/tests/eldercare/test_orm_mapping.py 校验一致性，任何一侧改动都会被测试拦住。
--
-- 设计约定
--   1. 主键：物理主键统一为自增 BIGINT `id`，业务码（elder_id 等）建唯一索引。
--      理由见 backend/app/modules/eldercare/base/__init__.py —— 与框架 CRUDBase
--      的 `update(id: int)` 等签名对齐，且避免随机字符串主键在 InnoDB 聚簇索引上
--      产生页分裂。对外 API 与报表仍以业务码为准。
--   2. 金额：一律 INT，单位「分」。入库、计算、对账全程整数运算，
--      仅展示层除以 100 转元，从根上消除浮点误差。不用 INT UNSIGNED 是为了
--      与 ORM 的 Integer 映射一致，且红冲/退款场景需要负值由 CHECK 单独约束。
--   3. 时间：DATETIME(3) 保留毫秒，便于签到时序回放。
--   4. 软删除：is_deleted + deleted_time 组合，不物理删除，满足审计与追溯要求。
--   5. 分区：t_order_log、t_device_event 按 RANGE COLUMNS(event_time) 月分区，
--      报告要求「热数据保留 3 个月」，用 MySQL 事件定期 DROP PARTITION 归档。
-- =============================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- =============================================================================
-- D3 空间网格：t_community（社区/街道网格，约 420 行）
-- =============================================================================
DROP TABLE IF EXISTS `t_community`;
CREATE TABLE `t_community` (
  `community_id`   VARCHAR(12)   NOT NULL               COMMENT '社区ID：区划 6 位 + 社区 6 位',
  `community_name` VARCHAR(64)   NOT NULL               COMMENT '社区名称',
  `street_code`    VARCHAR(9)    NOT NULL               COMMENT '所属街道行政区划码（区县 6 位 + 街道 3 位）',
  `grid_code`      VARCHAR(16)   NOT NULL               COMMENT '网格编号',
  `lng`            FLOAT         DEFAULT NULL           COMMENT '中心点经度',
  `lat`            FLOAT         DEFAULT NULL           COMMENT '中心点纬度',
  `elder_count`    INT           NOT NULL DEFAULT 0     COMMENT '在册老人数（冗余统计）',
  `status`         INT           NOT NULL DEFAULT 0     COMMENT '状态(0:启用 1:停用)',
  `id`             BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`     TINYINT(1)    NOT NULL DEFAULT 0     COMMENT '是否已删除(0:否 1:是)',
  `created_time`   DATETIME(3)   NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`   DATETIME(3)   NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`   DATETIME(3)   DEFAULT NULL           COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_community_id` (`community_id`),
  KEY `idx_community_street` (`street_code`),
  KEY `idx_community_is_deleted` (`is_deleted`),
  KEY `idx_community_created` (`created_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='社区网格表（D3）';

-- =============================================================================
-- D1 老人主档：t_elder（E01，约 13 万行）
-- =============================================================================
DROP TABLE IF EXISTS `t_elder`;
CREATE TABLE `t_elder` (
  `elder_id`        VARCHAR(12)  NOT NULL               COMMENT '老人ID：区划 6 位 + 序号 6 位',
  `name`            VARCHAR(20)  NOT NULL               COMMENT '姓名',
  `gender`          VARCHAR(1)   NOT NULL               COMMENT '性别(M:男 F:女)',
  `birth_date`      DATE         NOT NULL               COMMENT '出生日期',
  `id_card`         VARCHAR(18)  NOT NULL               COMMENT '身份证号；AES 加密存储，界面脱敏',
  `phone`           VARCHAR(20)  DEFAULT NULL           COMMENT '联系电话；用于告警通知',
  `ability_level`   INT          NOT NULL DEFAULT 0     COMMENT '能力等级(0:自理 1:轻度失能 2:中度失能 3:重度失能)',
  `subsidy_type`    INT          NOT NULL DEFAULT 0     COMMENT '补贴类型(0:无 1:高龄 2:失能护理 3:政府购买服务)',
  `living_arrange`  INT          NOT NULL DEFAULT 0     COMMENT '居住安排(0:独居 1:与配偶同住 2:与子女同住 3:子女异地 4:机构居住)',
  `main_supporter`  INT          NOT NULL DEFAULT 0     COMMENT '主要赡养人(0:子女 1:配偶 2:社会供养)',
  `community_id`    VARCHAR(12)  DEFAULT NULL           COMMENT '所属社区ID',
  `service_status`  INT          NOT NULL DEFAULT 0     COMMENT '服务状态(0:待建档 1:在服务 2:暂停 3:终止)',
  `archive_date`    DATE         DEFAULT NULL           COMMENT '建档日期',
  `remark`          TEXT         DEFAULT NULL           COMMENT '备注',
  `id`              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`      TINYINT(1)   NOT NULL DEFAULT 0     COMMENT '是否已删除(0:否 1:是)',
  `created_time`    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`    DATETIME(3)  DEFAULT NULL           COMMENT '删除时间',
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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='老人主档表（D1/E01）';

-- =============================================================================
-- D2 家庭关系：t_family（E02，约 26 万行）
-- =============================================================================
DROP TABLE IF EXISTS `t_family`;
CREATE TABLE `t_family` (
  `elder_id`     VARCHAR(12)  NOT NULL                  COMMENT '老人ID',
  `name`         VARCHAR(20)  NOT NULL                  COMMENT '家属姓名',
  `relation`     INT          NOT NULL DEFAULT 0        COMMENT '关系(0:子女 1:配偶 2:其他亲属 3:监护人 4:邻里)',
  `phone`        VARCHAR(20)  NOT NULL                  COMMENT '联系电话',
  `is_guardian`  INT          NOT NULL DEFAULT 0        COMMENT '是否监护人(0:否 1:是)',
  `is_emergency` INT          NOT NULL DEFAULT 0        COMMENT '是否紧急联系人(0:否 1:是)',
  `address`      VARCHAR(128) DEFAULT NULL              COMMENT '居住地址',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  KEY `idx_family_elder`      (`elder_id`),
  KEY `idx_family_is_deleted` (`is_deleted`),
  KEY `idx_family_created`    (`created_time`),
  CONSTRAINT `fk_family_elder` FOREIGN KEY (`elder_id`) REFERENCES `t_elder` (`elder_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='家属与监护人表（D2/E02）';

-- =============================================================================
-- D3 空间网格：t_address（E03，与老人 1:1）
-- =============================================================================
DROP TABLE IF EXISTS `t_address`;
CREATE TABLE `t_address` (
  `address_id`   VARCHAR(14)  NOT NULL                  COMMENT '地址ID：老人ID 12 位 + 序号 2 位',
  `elder_id`     VARCHAR(12)  NOT NULL                  COMMENT '老人ID（1:1）',
  `community_id` VARCHAR(12)  NOT NULL                  COMMENT '社区ID',
  `grid_code`    VARCHAR(16)  NOT NULL                  COMMENT '网格编号',
  `building`     VARCHAR(32)  DEFAULT NULL              COMMENT '楼栋',
  `unit_no`      VARCHAR(16)  DEFAULT NULL              COMMENT '单元',
  `room_no`      VARCHAR(16)  DEFAULT NULL              COMMENT '门牌号',
  `lng`          FLOAT        DEFAULT NULL              COMMENT '经度',
  `lat`          FLOAT        DEFAULT NULL              COMMENT '纬度',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_address_id` (`address_id`),
  UNIQUE KEY `uk_address_elder` (`elder_id`),
  KEY `idx_address_community` (`community_id`),
  KEY `idx_address_is_deleted` (`is_deleted`),
  KEY `idx_address_created`    (`created_time`),
  CONSTRAINT `fk_address_elder` FOREIGN KEY (`elder_id`) REFERENCES `t_elder` (`elder_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='住址与空间网格表（D3/E03）';

-- =============================================================================
-- D4 评估记录：t_assessment（E04，保留 5 年）
-- =============================================================================
DROP TABLE IF EXISTS `t_assessment`;
CREATE TABLE `t_assessment` (
  `assess_id`    VARCHAR(14)  NOT NULL                  COMMENT '评估流水号：区划 6 位 + 年度 4 位 + 序号 4 位',
  `elder_id`     VARCHAR(12)  NOT NULL                  COMMENT '老人ID',
  `assess_date`  DATE         NOT NULL                  COMMENT '评估日期',
  `next_date`    DATE         DEFAULT NULL              COMMENT '复评到期日；到期前 30 天生成待办',
  `adl_score`    INT          NOT NULL DEFAULT 0        COMMENT 'ADL 量表原始分',
  `iadl_score`   INT          NOT NULL DEFAULT 0        COMMENT 'IADL 量表原始分',
  `level`        INT          NOT NULL DEFAULT 0        COMMENT '评定等级(0—3)，与 elder.ability_level 同步',
  `assessor`     VARCHAR(20)  NOT NULL                  COMMENT '持证评估员',
  `assess_org`   VARCHAR(64)  DEFAULT NULL              COMMENT '评估机构',
  `status`       INT          NOT NULL DEFAULT 0        COMMENT '状态(0:草稿 1:待复核 2:已公示 3:已确认 9:作废)',
  `remark`       VARCHAR(255) DEFAULT NULL              COMMENT '评估说明',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_assess_id` (`assess_id`),
  KEY `idx_assess_elder_date`  (`elder_id`, `assess_date`),
  KEY `idx_assess_next_date`   (`next_date`),
  KEY `idx_assess_is_deleted`  (`is_deleted`),
  KEY `idx_assess_created`     (`created_time`),
  CONSTRAINT `ck_assess_level` CHECK (`level` BETWEEN 0 AND 3),
  CONSTRAINT `fk_assess_elder` FOREIGN KEY (`elder_id`) REFERENCES `t_elder` (`elder_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='能力评估记录表（D4/E04）';

-- =============================================================================
-- D5 设备台账：t_device（E05）
-- =============================================================================
DROP TABLE IF EXISTS `t_device`;
CREATE TABLE `t_device` (
  `device_id`     VARCHAR(12)  NOT NULL                 COMMENT '设备ID',
  `elder_id`      VARCHAR(12)  DEFAULT NULL             COMMENT '绑定老人ID；未绑定为空',
  `device_type`   INT          NOT NULL DEFAULT 1       COMMENT '类型(1:SOS按钮 2:手环 3:门磁 4:烟感 5:红外)',
  `device_sn`     VARCHAR(40)  NOT NULL                 COMMENT '设备序列号',
  `vendor`        VARCHAR(64)  DEFAULT NULL             COMMENT '厂商',
  `install_date`  DATE         DEFAULT NULL             COMMENT '安装日期',
  `online_status` INT          NOT NULL DEFAULT 0       COMMENT '在线状态(0:离线 1:在线)',
  `last_online`   DATETIME(3)  DEFAULT NULL             COMMENT '最后在线时间',
  `battery`       INT          DEFAULT NULL             COMMENT '电量百分比',
  `status`        INT          NOT NULL DEFAULT 0       COMMENT '状态(0:正常 1:停用 2:报废)',
  `id`            BIGINT       NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
  `is_deleted`    TINYINT(1)   NOT NULL DEFAULT 0       COMMENT '是否已删除(0:否 1:是)',
  `created_time`  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`  DATETIME(3)  DEFAULT NULL             COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_device_id` (`device_id`),
  UNIQUE KEY `uk_device_sn` (`device_sn`),
  KEY `idx_device_elder`      (`elder_id`),
  KEY `idx_device_is_deleted` (`is_deleted`),
  KEY `idx_device_created`    (`created_time`),
  CONSTRAINT `ck_device_battery` CHECK (`battery` IS NULL OR `battery` BETWEEN 0 AND 100),
  CONSTRAINT `fk_device_elder` FOREIGN KEY (`elder_id`) REFERENCES `t_elder` (`elder_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='智能设备台账表（D5/E05）';

-- =============================================================================
-- D5 设备事件：t_device_event（按月分区）
-- 分区表要求主键包含分区键，故 PK 为 (id, event_time)
-- =============================================================================
DROP TABLE IF EXISTS `t_device_event`;
CREATE TABLE `t_device_event` (
  `device_id`    VARCHAR(12)  NOT NULL                  COMMENT '设备ID',
  `event_time`   DATETIME(3)  NOT NULL                  COMMENT '事件时间',
  `event_type`   INT          NOT NULL                  COMMENT '事件类型(1:心跳 2:SOS 3:跌倒 4:离线 5:低电 6:开门)',
  `payload`      JSON         DEFAULT NULL              COMMENT '原始报文',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`, `event_time`),
  KEY `idx_devevent_device_time` (`device_id`, `event_time`),
  KEY `idx_devevent_is_deleted`  (`is_deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='设备事件表（D5，按月分区）'
PARTITION BY RANGE COLUMNS(`event_time`) (
  PARTITION p202511 VALUES LESS THAN ('2025-12-01'),
  PARTITION p202512 VALUES LESS THAN ('2026-01-01'),
  PARTITION p202601 VALUES LESS THAN ('2026-02-01'),
  PARTITION p202602 VALUES LESS THAN ('2026-03-01'),
  PARTITION p202603 VALUES LESS THAN ('2026-04-01'),
  PARTITION p202604 VALUES LESS THAN ('2026-05-01'),
  PARTITION pmax    VALUES LESS THAN (MAXVALUE)
);

-- =============================================================================
-- D6 预警台账：t_alert（E06）
-- =============================================================================
DROP TABLE IF EXISTS `t_alert`;
CREATE TABLE `t_alert` (
  `alert_id`     VARCHAR(16)  NOT NULL                  COMMENT '预警ID',
  `elder_id`     VARCHAR(12)  NOT NULL                  COMMENT '老人ID',
  `device_id`    VARCHAR(12)  DEFAULT NULL              COMMENT '设备ID；人工报警时为空',
  `alert_type`   INT          NOT NULL DEFAULT 1        COMMENT '类型(1:SOS 2:跌倒 3:体征异常 4:设备离线)',
  `alert_level`  INT          NOT NULL DEFAULT 1        COMMENT '等级(1:一般 2:较重 3:紧急 4:危急)',
  `trigger_time` DATETIME(3)  NOT NULL                  COMMENT '触发时间',
  `resp_time`    DATETIME(3)  DEFAULT NULL              COMMENT '响应时间；用于计算响应时长',
  `handler`      VARCHAR(20)  DEFAULT NULL              COMMENT '响应人',
  `result`       VARCHAR(100) DEFAULT NULL              COMMENT '处置结果',
  `status`       INT          NOT NULL DEFAULT 0        COMMENT '状态(0:待响应 1:已响应 2:已处置 3:误报)',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_alert_id` (`alert_id`),
  KEY `idx_alert_elder_time`  (`elder_id`, `trigger_time`),
  KEY `idx_alert_device`      (`device_id`),
  KEY `idx_alert_is_deleted`  (`is_deleted`),
  KEY `idx_alert_created`     (`created_time`),
  CONSTRAINT `ck_alert_level` CHECK (`alert_level` BETWEEN 1 AND 4),
  CONSTRAINT `fk_alert_elder`  FOREIGN KEY (`elder_id`)  REFERENCES `t_elder` (`elder_id`)  ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_alert_device` FOREIGN KEY (`device_id`) REFERENCES `t_device` (`device_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='预警记录表（D6/E06）';

-- =============================================================================
-- D11 供给：t_provider（E11）
-- =============================================================================
DROP TABLE IF EXISTS `t_provider`;
CREATE TABLE `t_provider` (
  `provider_id`   VARCHAR(10)   NOT NULL                COMMENT '服务商ID',
  `provider_name` VARCHAR(64)   NOT NULL                COMMENT '服务商名称',
  `license_no`    VARCHAR(40)   NOT NULL                COMMENT '资质编号',
  `service_scope` VARCHAR(100)  NOT NULL                COMMENT '服务范围',
  `contact_name`  VARCHAR(20)   DEFAULT NULL            COMMENT '联系人',
  `contact_phone` VARCHAR(20)   DEFAULT NULL            COMMENT '联系电话',
  `address`       VARCHAR(128)  DEFAULT NULL            COMMENT '地址',
  `rating`        DECIMAL(3,2)  NOT NULL DEFAULT 0.00   COMMENT '评级 0—5',
  `credit_score`  INT           NOT NULL DEFAULT 100    COMMENT '信用分 0—100',
  `status`        INT           NOT NULL DEFAULT 0      COMMENT '状态(0:正常 1:暂停 2:退出)',
  `id`            BIGINT        NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`    TINYINT(1)    NOT NULL DEFAULT 0      COMMENT '是否已删除(0:否 1:是)',
  `created_time`  DATETIME(3)   NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`  DATETIME(3)   NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`  DATETIME(3)   DEFAULT NULL            COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_provider_id` (`provider_id`),
  UNIQUE KEY `uk_provider_license` (`license_no`),
  KEY `idx_provider_is_deleted` (`is_deleted`),
  KEY `idx_provider_created`    (`created_time`),
  CONSTRAINT `ck_provider_rating`  CHECK (`rating` BETWEEN 0 AND 5),
  CONSTRAINT `ck_provider_credit`  CHECK (`credit_score` BETWEEN 0 AND 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='服务商表（D11/E11）';

-- =============================================================================
-- D11 供给：t_caregiver（E12）
-- =============================================================================
DROP TABLE IF EXISTS `t_caregiver`;
CREATE TABLE `t_caregiver` (
  `caregiver_id` VARCHAR(10)  NOT NULL                  COMMENT '护理员ID',
  `provider_id`  VARCHAR(10)  NOT NULL                  COMMENT '所属服务商ID',
  `name`         VARCHAR(20)  NOT NULL                  COMMENT '姓名',
  `gender`       VARCHAR(1)   NOT NULL DEFAULT 'F'      COMMENT '性别(M:男 F:女)',
  `phone`        VARCHAR(20)  NOT NULL                  COMMENT '联系电话',
  `cert_no`      VARCHAR(40)  DEFAULT NULL              COMMENT '护理员证书编号',
  `cert_level`   INT          NOT NULL DEFAULT 1        COMMENT '证书等级(1:初级 2:中级 3:高级 4:技师)',
  `skill_tags`   VARCHAR(100) DEFAULT NULL              COMMENT '技能标签，逗号分隔',
  `work_status`  INT          NOT NULL DEFAULT 0        COMMENT '工作状态(0:空闲 1:服务中 2:休假 3:离职)',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_caregiver_id` (`caregiver_id`),
  KEY `idx_caregiver_provider`   (`provider_id`),
  KEY `idx_caregiver_status`     (`work_status`),
  KEY `idx_caregiver_is_deleted` (`is_deleted`),
  KEY `idx_caregiver_created`    (`created_time`),
  CONSTRAINT `ck_caregiver_gender` CHECK (`gender` IN ('M', 'F')),
  CONSTRAINT `ck_caregiver_level`  CHECK (`cert_level` BETWEEN 1 AND 4),
  CONSTRAINT `fk_caregiver_provider` FOREIGN KEY (`provider_id`) REFERENCES `t_provider` (`provider_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='服务人员表（D11/E12）';

-- =============================================================================
-- D8 项目目录：t_service_item（E08）
-- =============================================================================
DROP TABLE IF EXISTS `t_service_item`;
CREATE TABLE `t_service_item` (
  `item_id`       VARCHAR(8)   NOT NULL                 COMMENT '服务项目ID',
  `item_name`     VARCHAR(64)  NOT NULL                 COMMENT '项目名称',
  `category`      INT          NOT NULL DEFAULT 1       COMMENT '六助分类(1:助餐 2:助浴 3:助洁 4:助医 5:助行 6:助急)',
  `unit`          VARCHAR(16)  NOT NULL DEFAULT '次'     COMMENT '计量单位',
  `duration`      INT          NOT NULL DEFAULT 60       COMMENT '标准时长（分钟）',
  `price`         INT          NOT NULL DEFAULT 0        COMMENT '标准价（分）',
  `subsidy_ratio` DECIMAL(4,2) NOT NULL DEFAULT 0.00     COMMENT '补贴比例 0—1',
  `status`        INT          NOT NULL DEFAULT 0        COMMENT '状态(0:上架 1:下架)',
  `id`            BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`    TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time`  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`  DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_item_id` (`item_id`),
  KEY `idx_item_category`    (`category`),
  KEY `idx_item_is_deleted`  (`is_deleted`),
  KEY `idx_item_created`     (`created_time`),
  CONSTRAINT `ck_item_category` CHECK (`category` BETWEEN 1 AND 6),
  CONSTRAINT `ck_item_ratio`    CHECK (`subsidy_ratio` BETWEEN 0 AND 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='服务项目表（D8/E08）';

-- =============================================================================
-- D8 计费规则：t_price_rule（可版本化）
-- =============================================================================
DROP TABLE IF EXISTS `t_price_rule`;
CREATE TABLE `t_price_rule` (
  `rule_version`   VARCHAR(12)  NOT NULL                COMMENT '规则版本号，如 PR20260101',
  `item_id`        VARCHAR(8)   NOT NULL                COMMENT '服务项目ID',
  `subsidy_type`   INT          NOT NULL DEFAULT 0      COMMENT '适用补贴类型(0—3)',
  `price`          INT          NOT NULL DEFAULT 0      COMMENT '该规则下的价格（分）',
  `subsidy_ratio`  DECIMAL(4,2) NOT NULL DEFAULT 0.00   COMMENT '补贴比例 0—1',
  `effective_date` DATE         NOT NULL                COMMENT '生效日期',
  `expire_date`    DATE         DEFAULT NULL            COMMENT '失效日期；NULL 表示长期有效',
  `status`         INT          NOT NULL DEFAULT 0      COMMENT '状态(0:生效 1:停用)',
  `id`             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`     TINYINT(1)   NOT NULL DEFAULT 0      COMMENT '是否已删除(0:否 1:是)',
  `created_time`   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`   DATETIME(3)  DEFAULT NULL            COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_rule_item_type` (`rule_version`, `item_id`, `subsidy_type`),
  KEY `idx_rule_version`     (`rule_version`),
  KEY `idx_rule_item`        (`item_id`),
  KEY `idx_rule_is_deleted`  (`is_deleted`),
  KEY `idx_rule_created`     (`created_time`),
  CONSTRAINT `ck_rule_ratio` CHECK (`subsidy_ratio` BETWEEN 0 AND 1),
  CONSTRAINT `fk_rule_item` FOREIGN KEY (`item_id`) REFERENCES `t_service_item` (`item_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='计费规则表（D8，版本化）';

-- =============================================================================
-- D7 工单主表：t_order（E07，约 180 万行）
-- status：0 待派 / 1 已派 / 2 已接 / 3 服务中 / 4 完成 / 5 已结算 / 9 取消
-- =============================================================================
DROP TABLE IF EXISTS `t_order`;
CREATE TABLE `t_order` (
  `order_id`       VARCHAR(16)  NOT NULL                COMMENT '工单ID：日期 8 位 + 序号 8 位',
  `elder_id`       VARCHAR(12)  NOT NULL                COMMENT '老人ID',
  `item_id`        VARCHAR(8)   NOT NULL                COMMENT '服务项目ID',
  `provider_id`    VARCHAR(10)  DEFAULT NULL            COMMENT '服务商ID；派单后非空',
  `caregiver_id`   VARCHAR(10)  DEFAULT NULL            COMMENT '护理员ID；派单后非空',
  `plan_time`      DATETIME(3)  NOT NULL                COMMENT '计划服务时间',
  `start_time`     DATETIME(3)  DEFAULT NULL            COMMENT '签到时间',
  `end_time`       DATETIME(3)  DEFAULT NULL            COMMENT '签退时间',
  `status`         INT          NOT NULL DEFAULT 0      COMMENT '状态(0:待派 1:已派 2:已接 3:服务中 4:完成 5:已结算 9:取消)',
  `amount`         INT          NOT NULL DEFAULT 0      COMMENT '工单总额（分）',
  `subsidy_amount` INT          NOT NULL DEFAULT 0      COMMENT '补贴金额（分）',
  `self_amount`    INT          NOT NULL DEFAULT 0      COMMENT '自费金额（分）',
  `rule_version`   VARCHAR(12)  DEFAULT NULL            COMMENT '计费所用规则版本',
  `source`         INT          NOT NULL DEFAULT 1      COMMENT '来源(1:小程序 2:电话 3:网格员代办 4:一键呼叫)',
  `creator`        VARCHAR(20)  DEFAULT NULL            COMMENT '受理人',
  `cancel_reason`  VARCHAR(100) DEFAULT NULL            COMMENT '取消原因',
  `id`             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`     TINYINT(1)   NOT NULL DEFAULT 0      COMMENT '是否已删除(0:否 1:是)',
  `created_time`   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`   DATETIME(3)  DEFAULT NULL            COMMENT '删除时间',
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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='服务工单主表（D7/E07）';

-- =============================================================================
-- D9 轨迹明细：t_order_log（E09，约 900 万行，按月分区）
-- =============================================================================
DROP TABLE IF EXISTS `t_order_log`;
CREATE TABLE `t_order_log` (
  `order_id`     VARCHAR(16)  NOT NULL                  COMMENT '工单ID',
  `event_time`   DATETIME(3)  NOT NULL                  COMMENT '事件时间',
  `event_type`   INT          NOT NULL                  COMMENT '事件类型(1:创建 2:派单 3:接单 4:签到 5:签退 6:完成 7:取消 8:改派)',
  `operator`     VARCHAR(20)  DEFAULT NULL              COMMENT '操作人',
  `from_status`  INT          DEFAULT NULL              COMMENT '变更前状态',
  `to_status`    INT          DEFAULT NULL              COMMENT '变更后状态',
  `lng`          FLOAT        DEFAULT NULL              COMMENT '签到经度',
  `lat`          FLOAT        DEFAULT NULL              COMMENT '签到纬度',
  `photo_url`    VARCHAR(255) DEFAULT NULL              COMMENT '现场照片地址',
  `remark`       VARCHAR(255) DEFAULT NULL              COMMENT '备注',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`, `event_time`),
  KEY `idx_orderlog_order_time` (`order_id`, `event_time`),
  KEY `idx_orderlog_is_deleted` (`is_deleted`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='工单轨迹明细表（D9/E09，按月分区）'
PARTITION BY RANGE COLUMNS(`event_time`) (
  PARTITION p202511 VALUES LESS THAN ('2025-12-01'),
  PARTITION p202512 VALUES LESS THAN ('2026-01-01'),
  PARTITION p202601 VALUES LESS THAN ('2026-02-01'),
  PARTITION p202602 VALUES LESS THAN ('2026-03-01'),
  PARTITION p202603 VALUES LESS THAN ('2026-04-01'),
  PARTITION p202604 VALUES LESS THAN ('2026-05-01'),
  PARTITION pmax    VALUES LESS THAN (MAXVALUE)
);

-- =============================================================================
-- D11 账单：t_bill（E15，与工单 1:1）
-- =============================================================================
DROP TABLE IF EXISTS `t_bill`;
CREATE TABLE `t_bill` (
  `bill_id`      VARCHAR(16)  NOT NULL                  COMMENT '账单ID，与工单一一对应',
  `order_id`     VARCHAR(16)  NOT NULL                  COMMENT '工单ID（唯一）',
  `elder_id`     VARCHAR(12)  NOT NULL                  COMMENT '老人ID',
  `total_amt`    INT          NOT NULL DEFAULT 0        COMMENT '账单总额（分）',
  `subsidy_amt`  INT          NOT NULL DEFAULT 0        COMMENT '补贴金额（分）',
  `self_amt`     INT          NOT NULL DEFAULT 0        COMMENT '自费金额（分）',
  `pay_status`   INT          NOT NULL DEFAULT 0        COMMENT '支付状态(0:未付 1:已付 2:已退)',
  `pay_time`     DATETIME(3)  DEFAULT NULL              COMMENT '支付时间',
  `pay_channel`  INT          DEFAULT NULL              COMMENT '支付渠道(1:微信 2:支付宝 3:现金 4:银行卡)',
  `settle_date`  DATE         DEFAULT NULL              COMMENT '结算日期；日终与支付流水校验',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_bill_id` (`bill_id`),
  UNIQUE KEY `uk_bill_order` (`order_id`),
  KEY `idx_bill_elder`       (`elder_id`),
  KEY `idx_bill_settle`      (`settle_date`),
  KEY `idx_bill_is_deleted`  (`is_deleted`),
  KEY `idx_bill_created`     (`created_time`),
  CONSTRAINT `ck_bill_amt` CHECK (`total_amt` = `subsidy_amt` + `self_amt`),
  CONSTRAINT `fk_bill_order` FOREIGN KEY (`order_id`) REFERENCES `t_order` (`order_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='账单表（D11/E15）';

-- =============================================================================
-- D11 支付流水：t_payment
-- =============================================================================
DROP TABLE IF EXISTS `t_payment`;
CREATE TABLE `t_payment` (
  `bill_id`      VARCHAR(16)  NOT NULL                  COMMENT '账单ID',
  `pay_channel`  INT          NOT NULL DEFAULT 1        COMMENT '渠道(1:微信 2:支付宝 3:现金 4:银行卡)',
  `pay_amt`      INT          NOT NULL DEFAULT 0        COMMENT '实付金额（分）',
  `trade_no`     VARCHAR(64)  DEFAULT NULL              COMMENT '第三方交易号',
  `pay_time`     DATETIME(3)  NOT NULL                  COMMENT '支付时间',
  `status`       INT          NOT NULL DEFAULT 0        COMMENT '状态(0:待支付 1:成功 2:失败 3:已退款)',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  KEY `idx_payment_bill`      (`bill_id`),
  KEY `idx_payment_trade`     (`trade_no`),
  KEY `idx_payment_is_deleted` (`is_deleted`),
  KEY `idx_payment_created`   (`created_time`),
  CONSTRAINT `fk_payment_bill` FOREIGN KEY (`bill_id`) REFERENCES `t_bill` (`bill_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='支付流水表（D11）';

-- =============================================================================
-- D11 补贴台账：t_subsidy（E14）
-- =============================================================================
DROP TABLE IF EXISTS `t_subsidy`;
CREATE TABLE `t_subsidy` (
  `elder_id`      VARCHAR(12)  NOT NULL                 COMMENT '老人ID',
  `order_id`      VARCHAR(16)  DEFAULT NULL             COMMENT '关联工单ID，可回溯',
  `subsidy_type`  INT          NOT NULL DEFAULT 1       COMMENT '补贴类型(1:高龄 2:失能护理 3:政府购买服务)',
  `subsidy_month` VARCHAR(7)   NOT NULL                 COMMENT '补贴月份 yyyy-MM',
  `amount`        INT          NOT NULL DEFAULT 0       COMMENT '补贴金额（分）',
  `audit_status`  INT          NOT NULL DEFAULT 0       COMMENT '审核状态(0:待审 1:通过 2:驳回)',
  `auditor`       VARCHAR(20)  DEFAULT NULL             COMMENT '审核人',
  `audit_time`    DATETIME(3)  DEFAULT NULL             COMMENT '审核时间',
  `id`            BIGINT       NOT NULL AUTO_INCREMENT  COMMENT '主键ID',
  `is_deleted`    TINYINT(1)   NOT NULL DEFAULT 0       COMMENT '是否已删除(0:否 1:是)',
  `created_time`  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`  DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`  DATETIME(3)  DEFAULT NULL             COMMENT '删除时间',
  PRIMARY KEY (`id`),
  KEY `idx_subsidy_elder_month` (`elder_id`, `subsidy_month`),
  KEY `idx_subsidy_order`       (`order_id`),
  KEY `idx_subsidy_is_deleted`  (`is_deleted`),
  KEY `idx_subsidy_created`     (`created_time`),
  CONSTRAINT `fk_subsidy_elder` FOREIGN KEY (`elder_id`) REFERENCES `t_elder` (`elder_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_subsidy_order` FOREIGN KEY (`order_id`) REFERENCES `t_order` (`order_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='补贴台账表（D11/E14）';

-- =============================================================================
-- D10 投诉：t_complaint（E10）
-- =============================================================================
DROP TABLE IF EXISTS `t_complaint`;
CREATE TABLE `t_complaint` (
  `complaint_id`   VARCHAR(16)  NOT NULL                COMMENT '投诉ID',
  `order_id`       VARCHAR(16)  DEFAULT NULL            COMMENT '关联工单ID',
  `elder_id`       VARCHAR(12)  NOT NULL                COMMENT '老人ID',
  `complaint_type` INT          NOT NULL DEFAULT 1      COMMENT '类型(1:服务态度 2:服务质量 3:超时 4:收费 5:其他)',
  `content`        VARCHAR(500) NOT NULL                COMMENT '投诉内容',
  `channel`        INT          NOT NULL DEFAULT 1      COMMENT '渠道(1:电话 2:小程序 3:来访 4:12345)',
  `status`         INT          NOT NULL DEFAULT 0      COMMENT '状态(0:待受理 1:处理中 2:已办结 3:已回退)',
  `handler`        VARCHAR(20)  DEFAULT NULL            COMMENT '处理人',
  `handle_result`  VARCHAR(500) DEFAULT NULL            COMMENT '处理结果',
  `handle_time`    DATETIME(3)  DEFAULT NULL            COMMENT '处理时间',
  `id`             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`     TINYINT(1)   NOT NULL DEFAULT 0      COMMENT '是否已删除(0:否 1:是)',
  `created_time`   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`   DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`   DATETIME(3)  DEFAULT NULL            COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_complaint_id` (`complaint_id`),
  KEY `idx_complaint_order`      (`order_id`),
  KEY `idx_complaint_elder`      (`elder_id`),
  KEY `idx_complaint_status`     (`status`),
  KEY `idx_complaint_is_deleted` (`is_deleted`),
  KEY `idx_complaint_created`    (`created_time`),
  CONSTRAINT `fk_complaint_order` FOREIGN KEY (`order_id`) REFERENCES `t_order` (`order_id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_complaint_elder` FOREIGN KEY (`elder_id`) REFERENCES `t_elder` (`elder_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='投诉表（D10/E10）';

-- =============================================================================
-- D10 回访：t_visit
-- =============================================================================
DROP TABLE IF EXISTS `t_visit`;
CREATE TABLE `t_visit` (
  `order_id`     VARCHAR(16)  NOT NULL                  COMMENT '工单ID',
  `elder_id`     VARCHAR(12)  NOT NULL                  COMMENT '老人ID',
  `visit_type`   INT          NOT NULL DEFAULT 1        COMMENT '类型(1:服务回访 2:投诉回访 3:例行关怀)',
  `visit_time`   DATETIME(3)  NOT NULL                  COMMENT '回访时间',
  `visitor`      VARCHAR(20)  DEFAULT NULL              COMMENT '回访人',
  `satisfaction` INT          DEFAULT NULL              COMMENT '满意度 1—5；未接通时为空',
  `visit_result` VARCHAR(255) DEFAULT NULL              COMMENT '回访记录',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  KEY `idx_visit_order`      (`order_id`),
  KEY `idx_visit_elder_time` (`elder_id`, `visit_time`),
  KEY `idx_visit_is_deleted` (`is_deleted`),
  KEY `idx_visit_created`    (`created_time`),
  CONSTRAINT `ck_visit_satisfaction` CHECK (`satisfaction` IS NULL OR `satisfaction` BETWEEN 1 AND 5),
  CONSTRAINT `fk_visit_order` FOREIGN KEY (`order_id`) REFERENCES `t_order` (`order_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='回访记录表（D10/E10）';

-- =============================================================================
-- D12 信用记录：t_credit（E13，季度评分）
-- =============================================================================
DROP TABLE IF EXISTS `t_credit`;
CREATE TABLE `t_credit` (
  `provider_id`     VARCHAR(10)  NOT NULL               COMMENT '服务商ID',
  `quarter`         VARCHAR(6)   NOT NULL               COMMENT '季度标识 yyyyQq，如 2026Q1',
  `score`           INT          NOT NULL DEFAULT 100   COMMENT '信用分 0—100',
  `order_count`     INT          NOT NULL DEFAULT 0     COMMENT '本季度完成工单数',
  `complaint_count` INT          NOT NULL DEFAULT 0     COMMENT '本季度投诉数',
  `on_time_rate`    DECIMAL(5,2) NOT NULL DEFAULT 0.00  COMMENT '准时率（%）',
  `deduct_reason`   VARCHAR(255) DEFAULT NULL           COMMENT '扣分原因',
  `rank_no`         INT          DEFAULT NULL           COMMENT '区级排名',
  `id`              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `is_deleted`      TINYINT(1)   NOT NULL DEFAULT 0     COMMENT '是否已删除(0:否 1:是)',
  `created_time`    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time`    DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time`    DATETIME(3)  DEFAULT NULL           COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_credit_provider_quarter` (`provider_id`, `quarter`),
  KEY `idx_credit_quarter_rank` (`quarter`, `rank_no`),
  KEY `idx_credit_is_deleted`   (`is_deleted`),
  KEY `idx_credit_created`      (`created_time`),
  CONSTRAINT `ck_credit_score` CHECK (`score` BETWEEN 0 AND 100),
  CONSTRAINT `fk_credit_provider` FOREIGN KEY (`provider_id`) REFERENCES `t_provider` (`provider_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='信用记录表（D12/E13）';

-- =============================================================================
-- D12 监管检查：t_supervision
-- =============================================================================
DROP TABLE IF EXISTS `t_supervision`;
CREATE TABLE `t_supervision` (
  `provider_id`  VARCHAR(10)  NOT NULL                  COMMENT '服务商ID',
  `check_type`   INT          NOT NULL DEFAULT 1        COMMENT '检查类型(1:例行检查 2:专项检查 3:投诉核查 4:飞行检查)',
  `check_date`   DATE         NOT NULL                  COMMENT '检查日期',
  `inspector`    VARCHAR(20)  NOT NULL                  COMMENT '检查人',
  `result`       INT          NOT NULL DEFAULT 0        COMMENT '结论(0:合格 1:基本合格 2:不合格)',
  `issue_desc`   VARCHAR(500) DEFAULT NULL              COMMENT '问题描述',
  `rectify_date` DATE         DEFAULT NULL              COMMENT '整改期限',
  `status`       INT          NOT NULL DEFAULT 0        COMMENT '状态(0:待整改 1:整改中 2:已闭环)',
  `id`           BIGINT       NOT NULL AUTO_INCREMENT   COMMENT '主键ID',
  `is_deleted`   TINYINT(1)   NOT NULL DEFAULT 0        COMMENT '是否已删除(0:否 1:是)',
  `created_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
  `updated_time` DATETIME(3)  NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',
  `deleted_time` DATETIME(3)  DEFAULT NULL              COMMENT '删除时间',
  PRIMARY KEY (`id`),
  KEY `idx_supervision_provider_date` (`provider_id`, `check_date`),
  KEY `idx_supervision_is_deleted`    (`is_deleted`),
  KEY `idx_supervision_created`       (`created_time`),
  CONSTRAINT `fk_supervision_provider` FOREIGN KEY (`provider_id`) REFERENCES `t_provider` (`provider_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='监管检查记录表（D12）';

SET FOREIGN_KEY_CHECKS = 1;

-- =============================================================================
-- 汇总：21 张物理表，覆盖报告表 5-4 的 D1—D12 全部逻辑数据存储
--   D1  t_elder              D2  t_family            D3  t_community / t_address
--   D4  t_assessment         D5  t_device / t_device_event
--   D6  t_alert              D7  t_order             D8  t_service_item / t_price_rule
--   D9  t_order_log          D10 t_complaint / t_visit
--   D11 t_provider / t_caregiver / t_bill / t_payment / t_subsidy
--   D12 t_supervision / t_credit
-- =============================================================================
