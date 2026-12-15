-- =============================================================================
-- 数据一致性验证脚本
--
-- 用法： mysql -uroot ylms < sql/03_verify.sql
-- 期望： 每个检查项 returned_rows 均为 0。
--       最后一段输出各表行数，用于核对 test.sql 的数据量。
--
-- 这些不变量与 sql/gen_test_data.py 的生成规则严格对应，
-- 也由 backend/tests/eldercare/test_data_integrity_mysql.py 在真实 MySQL 上回归。
-- =============================================================================

SET NAMES utf8mb4;

SELECT '=== 一、金额勾稽 ===' AS section;

SELECT 'V01 工单金额 != 补贴 + 自费' AS check_item, COUNT(*) AS returned_rows
FROM t_order WHERE amount <> subsidy_amount + self_amount
UNION ALL
SELECT 'V02 账单金额 != 补贴 + 自费', COUNT(*)
FROM t_bill WHERE total_amt <> subsidy_amt + self_amt
UNION ALL
SELECT 'V03 账单金额与工单金额不一致', COUNT(*)
FROM t_bill b JOIN t_order o ON o.order_id = b.order_id
WHERE b.total_amt <> o.amount OR b.subsidy_amt <> o.subsidy_amount OR b.self_amt <> o.self_amount
UNION ALL
SELECT 'V04 支付流水金额大于自费金额', COUNT(*)
FROM t_payment p JOIN t_bill b ON b.bill_id = p.bill_id
WHERE p.pay_amt > b.self_amt
UNION ALL
SELECT 'V05 补贴台账金额与工单不一致', COUNT(*)
FROM t_subsidy s JOIN t_order o ON o.order_id = s.order_id
WHERE s.amount <> o.subsidy_amount
UNION ALL
SELECT 'V06 出现负数金额', COUNT(*)
FROM (SELECT amount AS v FROM t_order
      UNION ALL SELECT subsidy_amount FROM t_order
      UNION ALL SELECT self_amount FROM t_order
      UNION ALL SELECT total_amt FROM t_bill
      UNION ALL SELECT pay_amt FROM t_payment) AS x
WHERE v < 0;

SELECT '=== 二、状态机勾稽 ===' AS section;

SELECT 'V07 已结算工单无账单' AS check_item, COUNT(*) AS returned_rows
FROM t_order o LEFT JOIN t_bill b ON b.order_id = o.order_id
WHERE o.status = 5 AND b.id IS NULL
UNION ALL
SELECT 'V08 未完成工单却有账单', COUNT(*)
FROM t_order o JOIN t_bill b ON b.order_id = o.order_id
WHERE o.status NOT IN (4, 5)
UNION ALL
SELECT 'V09 已付账单无成功支付流水', COUNT(*)
FROM t_bill b LEFT JOIN t_payment p ON p.bill_id = b.bill_id AND p.status = 1
WHERE b.pay_status = 1 AND p.id IS NULL
UNION ALL
SELECT 'V10 已结算工单但账单未付', COUNT(*)
FROM t_order o JOIN t_bill b ON b.order_id = o.order_id
WHERE o.status = 5 AND b.pay_status <> 1
UNION ALL
SELECT 'V11 服务中/已完成工单缺签到轨迹', COUNT(*)
FROM t_order o
WHERE o.status IN (3, 4, 5)
  AND NOT EXISTS (SELECT 1 FROM t_order_log l WHERE l.order_id = o.order_id AND l.event_type = 4)
UNION ALL
SELECT 'V12 已完成工单缺签退轨迹', COUNT(*)
FROM t_order o
WHERE o.status IN (4, 5)
  AND NOT EXISTS (SELECT 1 FROM t_order_log l WHERE l.order_id = o.order_id AND l.event_type = 5)
UNION ALL
SELECT 'V13 已派单但无服务商或护理员', COUNT(*)
FROM t_order WHERE status IN (1, 2, 3, 4, 5) AND (provider_id IS NULL OR caregiver_id IS NULL)
UNION ALL
SELECT 'V14 工单状态超出枚举范围', COUNT(*)
FROM t_order WHERE status NOT IN (0, 1, 2, 3, 4, 5, 9);

SELECT '=== 三、引用完整性 ===' AS section;

SELECT 'V15 孤儿家属记录' AS check_item, COUNT(*) AS returned_rows
FROM t_family f LEFT JOIN t_elder e ON e.elder_id = f.elder_id WHERE e.id IS NULL
UNION ALL
SELECT 'V16 孤儿住址记录', COUNT(*)
FROM t_address a LEFT JOIN t_elder e ON e.elder_id = a.elder_id WHERE e.id IS NULL
UNION ALL
SELECT 'V17 孤儿评估记录', COUNT(*)
FROM t_assessment a LEFT JOIN t_elder e ON e.elder_id = a.elder_id WHERE e.id IS NULL
UNION ALL
SELECT 'V18 孤儿设备记录', COUNT(*)
FROM t_device d LEFT JOIN t_elder e ON e.elder_id = d.elder_id WHERE d.elder_id IS NOT NULL AND e.id IS NULL
UNION ALL
SELECT 'V19 孤儿设备事件', COUNT(*)
FROM t_device_event ev LEFT JOIN t_device d ON d.device_id = ev.device_id WHERE d.id IS NULL
UNION ALL
SELECT 'V20 孤儿预警记录', COUNT(*)
FROM t_alert al LEFT JOIN t_elder e ON e.elder_id = al.elder_id WHERE e.id IS NULL
UNION ALL
SELECT 'V21 孤儿护理员（服务商不存在）', COUNT(*)
FROM t_caregiver c LEFT JOIN t_provider p ON p.provider_id = c.provider_id WHERE p.id IS NULL
UNION ALL
SELECT 'V22 孤儿工单（老人不存在）', COUNT(*)
FROM t_order o LEFT JOIN t_elder e ON e.elder_id = o.elder_id WHERE e.id IS NULL
UNION ALL
SELECT 'V23 孤儿轨迹（工单不存在）', COUNT(*)
FROM t_order_log l LEFT JOIN t_order o ON o.order_id = l.order_id WHERE o.id IS NULL
UNION ALL
SELECT 'V24 孤儿账单', COUNT(*)
FROM t_bill b LEFT JOIN t_order o ON o.order_id = b.order_id WHERE o.id IS NULL
UNION ALL
SELECT 'V25 孤儿支付流水', COUNT(*)
FROM t_payment p LEFT JOIN t_bill b ON b.bill_id = p.bill_id WHERE b.id IS NULL
UNION ALL
SELECT 'V26 孤儿补贴台账', COUNT(*)
FROM t_subsidy s LEFT JOIN t_elder e ON e.elder_id = s.elder_id WHERE e.id IS NULL
UNION ALL
SELECT 'V27 孤儿投诉（工单不存在）', COUNT(*)
FROM t_complaint c LEFT JOIN t_order o ON o.order_id = c.order_id WHERE c.order_id IS NOT NULL AND o.id IS NULL
UNION ALL
SELECT 'V28 孤儿回访（工单不存在）', COUNT(*)
FROM t_visit v LEFT JOIN t_order o ON o.order_id = v.order_id WHERE o.id IS NULL
UNION ALL
SELECT 'V29 孤儿信用记录', COUNT(*)
FROM t_credit cr LEFT JOIN t_provider p ON p.provider_id = cr.provider_id WHERE p.id IS NULL
UNION ALL
SELECT 'V30 孤儿监管记录', COUNT(*)
FROM t_supervision sp LEFT JOIN t_provider p ON p.provider_id = sp.provider_id WHERE p.id IS NULL;

SELECT '=== 四、唯一性与字段合法性 ===' AS section;

SELECT 'V31 身份证号非 18 位' AS check_item, COUNT(*) AS returned_rows
FROM t_elder WHERE CHAR_LENGTH(id_card) <> 18
UNION ALL
SELECT 'V32 身份证号重复', COUNT(*)
FROM (SELECT id_card FROM t_elder GROUP BY id_card HAVING COUNT(*) > 1) x
UNION ALL
SELECT 'V33 老人无住址记录', COUNT(*)
FROM t_elder e LEFT JOIN t_address a ON a.elder_id = e.elder_id WHERE a.id IS NULL
UNION ALL
SELECT 'V34 老人无家属联系人', COUNT(*)
FROM t_elder e LEFT JOIN t_family f ON f.elder_id = e.elder_id WHERE f.id IS NULL
UNION ALL
SELECT 'V35 同一工单出现多张账单', COUNT(*)
FROM (SELECT order_id FROM t_bill GROUP BY order_id HAVING COUNT(*) > 1) x
UNION ALL
SELECT 'V36 计费规则版本重复', COUNT(*)
FROM (SELECT rule_version, item_id, subsidy_type FROM t_price_rule
      GROUP BY rule_version, item_id, subsidy_type HAVING COUNT(*) > 1) x
UNION ALL
SELECT 'V37 信用记录季度重复', COUNT(*)
FROM (SELECT provider_id, quarter FROM t_credit
      GROUP BY provider_id, quarter HAVING COUNT(*) > 1) x
UNION ALL
SELECT 'V38 社区在册老人数统计失准', COUNT(*)
FROM t_community c
LEFT JOIN (SELECT community_id, COUNT(*) AS n FROM t_elder GROUP BY community_id) s
       ON s.community_id = c.community_id
WHERE c.elder_count <> COALESCE(s.n, 0)
UNION ALL
SELECT 'V39 性别取值非法', COUNT(*)
FROM t_elder WHERE gender NOT IN ('M', 'F')
UNION ALL
SELECT 'V40 能力等级超出 0—3', COUNT(*)
FROM t_elder WHERE ability_level NOT BETWEEN 0 AND 3;

SELECT '=== 五、分区与数据量 ===' AS section;

SELECT 'V41 轨迹事件时间落到 pmax 分区（未预建分区）' AS check_item, COUNT(*) AS returned_rows
FROM t_order_log WHERE event_time >= '2026-05-01'
UNION ALL
SELECT 'V42 设备事件落到 pmax 分区', COUNT(*)
FROM t_device_event WHERE event_time >= '2026-05-01';

-- 分区裁剪验证：该查询应只扫描 p202601 一个分区
EXPLAIN SELECT COUNT(*) FROM t_order_log WHERE event_time >= '2026-01-01' AND event_time < '2026-02-01';

-- 各表行数
SELECT 't_community' AS tbl, COUNT(*) AS rows_cnt FROM t_community
UNION ALL SELECT 't_elder', COUNT(*) FROM t_elder
UNION ALL SELECT 't_family', COUNT(*) FROM t_family
UNION ALL SELECT 't_address', COUNT(*) FROM t_address
UNION ALL SELECT 't_assessment', COUNT(*) FROM t_assessment
UNION ALL SELECT 't_device', COUNT(*) FROM t_device
UNION ALL SELECT 't_device_event', COUNT(*) FROM t_device_event
UNION ALL SELECT 't_alert', COUNT(*) FROM t_alert
UNION ALL SELECT 't_provider', COUNT(*) FROM t_provider
UNION ALL SELECT 't_caregiver', COUNT(*) FROM t_caregiver
UNION ALL SELECT 't_service_item', COUNT(*) FROM t_service_item
UNION ALL SELECT 't_price_rule', COUNT(*) FROM t_price_rule
UNION ALL SELECT 't_order', COUNT(*) FROM t_order
UNION ALL SELECT 't_order_log', COUNT(*) FROM t_order_log
UNION ALL SELECT 't_bill', COUNT(*) FROM t_bill
UNION ALL SELECT 't_payment', COUNT(*) FROM t_payment
UNION ALL SELECT 't_subsidy', COUNT(*) FROM t_subsidy
UNION ALL SELECT 't_complaint', COUNT(*) FROM t_complaint
UNION ALL SELECT 't_visit', COUNT(*) FROM t_visit
UNION ALL SELECT 't_credit', COUNT(*) FROM t_credit
UNION ALL SELECT 't_supervision', COUNT(*) FROM t_supervision;
