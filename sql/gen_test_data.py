# -*- coding: utf-8 -*-
"""生成 sql/02_test_data.sql：覆盖 21 张表、>3000 行业务测试数据。

数据设计要点
------------
1. **主键**：物理主键 `id` 由 MySQL 自增，脚本不显式写入；
   业务码（elder_id / order_id / …）作为唯一列写入，与 ORM 模型一一对应。
2. **引用完整性**：所有外键只引用本文件已插入的父行，
   脚本先 SET FOREIGN_KEY_CHECKS=0 再恢复，保证顺序无关。
3. **业务勾稽**（这些不变量同时被 tests/eldercare/test_data_integrity_mysql.py 校验）：
   - t_order.amount = subsidy_amount + self_amount
   - t_bill.total_amt = subsidy_amt + self_amt，且与所属工单金额一致
   - 仅 status ∈ {4,5} 的工单生成账单；仅 status = 5 的账单标记已付并生成支付流水
   - status ∈ {3,4,5} 的工单必有签到轨迹；status ∈ {4,5} 必有签退轨迹
   - 身份证 18 位且通过 GB 11643-1999 校验位验证，全局唯一
4. **分区**：t_order_log / t_device_event 的 event_time 落在已建分区 p202512—p202604。
5. **软删除样本**：少量回访、监管记录标记 is_deleted=1，用于验证 ORM 过滤逻辑。

用法： python -I gen_test_data.py
"""
from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(20260101)

OUT = Path(__file__).with_name("02_test_data.sql")

DISTRICTS = ["310101", "310104", "310105", "310106", "310107", "310109"]
DISTRICT_NAME = {
    "310101": "黄浦区", "310104": "徐汇区", "310105": "长宁区",
    "310106": "静安区", "310107": "普陀区", "310109": "虹口区",
}
# 街道行政区划码 = 区县 6 位 + 街道 3 位
STREETS = [f"{d}{k:02d}0" for d in DISTRICTS for k in range(1, 4)]

SURNAME = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华"
GIVEN_M = ["建国", "国强", "志明", "德海", "文彬", "守义", "长庚", "福生", "金山", "有德", "宝善", "振华"]
GIVEN_F = ["秀英", "桂兰", "淑珍", "玉梅", "素英", "凤霞", "月华", "慧珍", "翠兰", "美英", "兰芝", "雅琴"]

CAREGIVER_SURNAME = "王李张刘陈杨黄周吴徐孙马朱胡郭何高林罗"
CAREGIVER_GIVEN = ["丽", "芳", "敏", "静", "娟", "燕", "霞", "萍", "磊", "强", "军", "涛", "斌", "勇", "杰"]

PROVIDER_NAMES = [
    "安康居家养老服务社", "颐和养老服务中心", "福寿康护理站", "夕阳红家政服务有限公司",
    "暖心社区服务社", "乐龄助老服务中心", "和顺护理服务有限公司", "仁爱居家照护中心",
    "福寿园养老服务社", "慈光助老服务有限公司", "康泰居家护理站", "敬老家园服务中心",
]

ITEM_DEFS = [
    # (item_id, 名称, 六助分类, 单位, 时长分钟, 单价分, 补贴比例)
    ("SI000001", "助餐上门（午餐）", 1, "次", 60, 1800, 0.60),
    ("SI000002", "助餐上门（晚餐）", 1, "次", 60, 1800, 0.60),
    ("SI000003", "助浴上门服务", 2, "次", 90, 12000, 0.50),
    ("SI000004", "协助擦身清洁", 2, "次", 60, 6000, 0.50),
    ("SI000005", "居家保洁（2 小时）", 3, "次", 120, 8000, 0.40),
    ("SI000006", "衣物洗涤整理", 3, "次", 60, 4000, 0.40),
    ("SI000007", "陪同就医", 4, "次", 180, 15000, 0.55),
    ("SI000008", "代配药服务", 4, "次", 60, 3000, 0.55),
    ("SI000009", "陪同外出散步", 5, "次", 90, 5000, 0.35),
    ("SI000010", "代办缴费事项", 5, "次", 45, 2500, 0.35),
    ("SI000011", "紧急上门探视", 6, "次", 30, 3500, 0.80),
    ("SI000012", "夜间值守陪护", 6, "次", 480, 20000, 0.45),
]

T0 = datetime(2025, 11, 20, 9, 0, 0)


def id_check_digit(body17: str) -> str:
    """GB 11643-1999 身份证校验位。"""
    w = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    m = "10X98765432"
    return m[sum(int(c) * wi for c, wi in zip(body17, w)) % 11]


def cn_name(surname_pool: str, given_pool: list[str]) -> str:
    return random.choice(surname_pool) + random.choice(given_pool)


def q(v) -> str:
    """SQL 字面量转义。"""
    if v is None:
        return "NULL"
    return "'" + str(v).replace("\\", "\\\\").replace("'", "''") + "'"


def dt(v: datetime | None) -> str:
    return "NULL" if v is None else q(v.strftime("%Y-%m-%d %H:%M:%S") + ".000")


def d(v: date | None) -> str:
    return "NULL" if v is None else q(v.strftime("%Y-%m-%d"))


lines: list[str] = []
add = lines.append
ROW_COUNT: dict[str, int] = {}


def insert(table: str, cols: list[str], rows: list[str]) -> None:
    if not rows:
        return
    ROW_COUNT[table] = ROW_COUNT.get(table, 0) + len(rows)
    add(f"\n-- {table}：{len(rows)} 行")
    add(f"INSERT INTO `{table}` ({', '.join('`' + c + '`' for c in cols)}) VALUES")
    add(",\n".join(rows) + ";")


def emit_elder_count_backfill(population: list[dict]) -> None:
    """回填社区在册老人数（与 t_elder 行数保持一致，避免统计字段失真）。

    必须在「主档首批 + 补充批次」全部产出之后再调用，否则 ``03_verify.sql``
    的 V38（社区 elder_count = 实际老人数）会失败。
    """
    cnt: dict[str, int] = {}
    for e in population:
        cnt[e["comm"]] = cnt.get(e["comm"], 0) + 1
    add("\n-- 回填社区在册老人数（与 t_elder 行数一致）")
    for cid, n in cnt.items():
        add(f"UPDATE `t_community` SET `elder_count` = {n} WHERE `community_id` = {q(cid)};")


# ============================================================ 1. 社区网格
communities: list[dict] = []
for i, street in enumerate(STREETS):
    for j in range(1, 4):
        communities.append({
            "id": f"{street[:6]}{i + 1:02d}{j:02d}",
            "name": f"{DISTRICT_NAME[street[:6]]}{i % 3 + 1}街道第{j}社区",
            "street": street,
            "grid": f"G{street[:6]}-{i + 1:02d}{j:02d}",
            "lng": round(121.40 + i * 0.012 + j * 0.003, 6),
            "lat": round(31.18 + i * 0.009 + j * 0.002, 6),
        })

insert(
    "t_community",
    ["community_id", "community_name", "street_code", "grid_code", "lng", "lat",
     "elder_count", "status", "created_time", "updated_time"],
    [f"({q(c['id'])}, {q(c['name'])}, {q(c['street'])}, {q(c['grid'])}, "
     f"{c['lng']}, {c['lat']}, 0, 0, {dt(T0)}, {dt(T0)})" for c in communities],
)

# ============================================================ 2. 老人主档
ELDER_N = 160
elders: list[dict] = []
used_card: set[str] = set()
for i in range(ELDER_N):
    dist = DISTRICTS[i % len(DISTRICTS)]
    gender = "M" if i % 2 == 0 else "F"
    birth = date(1930 + (i % 26), (i % 12) + 1, (i % 27) + 1)
    seq = 0
    while True:
        body = f"{dist}{birth:%Y%m%d}{seq:03d}"
        card = body + id_check_digit(body)
        if card not in used_card:
            used_card.add(card)
            break
        seq += 1
    ability = 0 if i % 7 == 0 else (1 if i % 3 == 0 else (2 if i % 5 == 0 else (3 if i % 11 == 0 else 0)))
    subsidy = 0 if i % 6 == 0 else (1 if birth.year <= 1945 else (2 if ability >= 2 else 3))
    comm = communities[i % len(communities)]
    archive = date(2025, 1, 1) + timedelta(days=(i * 3) % 330)
    elders.append({
        "id": f"{dist}{i + 1:06d}",
        "name": cn_name(SURNAME, GIVEN_M if gender == "M" else GIVEN_F),
        "gender": gender, "birth": birth, "card": card,
        "phone": "1" + random.choice("3589") + str(random.randint(100000000, 999999999)),
        "ability": ability, "subsidy": subsidy,
        "living": i % 5, "supporter": i % 3,
        "comm": comm["id"], "archive": archive,
    })

insert(
    "t_elder",
    ["elder_id", "name", "gender", "birth_date", "id_card", "phone", "ability_level",
     "subsidy_type", "living_arrange", "main_supporter", "community_id", "service_status",
     "archive_date", "remark", "created_time", "updated_time"],
    [f"({q(e['id'])}, {q(e['name'])}, {q(e['gender'])}, {d(e['birth'])}, {q(e['card'])}, "
     f"{q(e['phone'])}, {e['ability']}, {e['subsidy']}, {e['living']}, {e['supporter']}, "
     f"{q(e['comm'])}, 1, {d(e['archive'])}, NULL, "
     f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=9))}, "
     f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=9))})"
     for e in elders],
)

# ============================================================ 2b. 补充批次（100 位老人）
# 首批 160 位之外再补 100 位，序号从 161 接续，elder_id 天然不与首批冲突。
# 定位是「2026 年新入册、尚未产生服务单」的在册老人：只配住址、家属、能力评估，
# 不进 t_order 及其下游 —— 工单/账单/轨迹有严格状态机勾稽（V07—V13），
# 给新入册老人凭空造已完成工单反而失真。
#
# 补充批次用**独立的随机流**（seed 20260501，跑完即恢复主随机流），
# 这样首批 160 位老人及后续所有表的数据与历史版本逐字一致 ——
# 重跑生成器的 diff 就只有新增的那些行。
EXTRA_N = 100
EXTRA_SEED = 20260501
_main_rng_state = random.getstate()
random.seed(EXTRA_SEED)

extra_elders: list[dict] = []
for k in range(EXTRA_N):
    i = ELDER_N + k
    dist = DISTRICTS[i % len(DISTRICTS)]
    gender = "M" if i % 2 == 0 else "F"
    birth = date(1933 + (i % 22), ((i * 5) % 12) + 1, ((i * 7) % 27) + 1)
    seq = 0
    while True:
        body = f"{dist}{birth:%Y%m%d}{seq:03d}"
        card = body + id_check_digit(body)
        if card not in used_card:
            used_card.add(card)
            break
        seq += 1
    ability = i % 4
    subsidy = 0 if i % 5 == 0 else (1 if birth.year <= 1945 else (2 if ability >= 2 else 3))
    comm = communities[i % len(communities)]
    archive = date(2026, 1, 2) + timedelta(days=(k * 3) % 110)
    # 评估分档与新入册时的能力等级一致（ADL <30→3 级、<50→2 级、<70→1 级，其余自理）
    adl = random.randint({3: 10, 2: 30, 1: 50, 0: 70}[ability],
                         {3: 29, 2: 49, 1: 69, 0: 100}[ability])
    extra_elders.append({
        "id": f"{dist}{i + 1:06d}",
        "name": cn_name(SURNAME, GIVEN_M if gender == "M" else GIVEN_F),
        "gender": gender, "birth": birth, "card": card,
        "phone": "1" + random.choice("3589") + str(random.randint(100000000, 999999999)),
        "ability": ability, "subsidy": subsidy,
        "living": k % 5, "supporter": k % 3,
        "comm": comm["id"], "archive": archive,
        "adl": adl, "iadl": random.randint(10, 100),
        "assess": min(archive + timedelta(days=3 + (k % 20)), date(2026, 4, 30)),
        "assessor": cn_name("陈孙李", ["评估员", "医师", "护士"]),
    })

insert(
    "t_elder",
    ["elder_id", "name", "gender", "birth_date", "id_card", "phone", "ability_level",
     "subsidy_type", "living_arrange", "main_supporter", "community_id", "service_status",
     "archive_date", "remark", "created_time", "updated_time"],
    [f"({q(e['id'])}, {q(e['name'])}, {q(e['gender'])}, {d(e['birth'])}, {q(e['card'])}, "
     f"{q(e['phone'])}, {e['ability']}, {e['subsidy']}, {e['living']}, {e['supporter']}, "
     f"{q(e['comm'])}, 1, {d(e['archive'])}, {q('补充批次：2026 年新入册，待首单')}, "
     f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=9))}, "
     f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=9))})"
     for e in extra_elders],
)

# 补充批次的家属联系人（每位 1 位监护人兼紧急联系人，避开首批 1—2 位家属的规律）
extra_family_rows = [
    f"({q(e['id'])}, {q(cn_name(SURNAME, GIVEN_M + GIVEN_F))}, {k % 5}, "
    f"{q('1' + random.choice('3589') + str(random.randint(100000000, 999999999)))}, 1, 1, "
    f"{q(DISTRICT_NAME[e['comm'][:6]] + '某某路' + str(random.randint(10, 999)) + '号')}, "
    f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=10))}, "
    f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=10))})"
    for k, e in enumerate(extra_elders)
]
insert(
    "t_family",
    ["elder_id", "name", "relation", "phone", "is_guardian", "is_emergency",
     "address", "created_time", "updated_time"],
    extra_family_rows,
)

# 补充批次的住址（address_id = elder_id 12 位 + 序号 2 位，与首批同一规则）
extra_address_rows = [
    f"({q(e['id'] + f'{k % 100:02d}')}, {q(e['id'])}, {q(e['comm'])}, "
    f"{q('G' + e['comm'][:6] + '-' + e['comm'][8:])}, "
    f"{q(str(random.randint(1, 30)) + '号楼')}, {q(str(random.randint(1, 4)) + '单元')}, "
    f"{q(str(random.randint(101, 1806)) + '室')}, "
    f"{round(121.40 + (k % 40) * 0.004, 6)}, {round(31.18 + (k % 30) * 0.003, 6)}, "
    f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=10))}, "
    f"{dt(datetime.combine(e['archive'], datetime.min.time()) + timedelta(hours=10))})"
    for k, e in enumerate(extra_elders)
]
insert(
    "t_address",
    ["address_id", "elder_id", "community_id", "grid_code", "building", "unit_no",
     "room_no", "lng", "lat", "created_time", "updated_time"],
    extra_address_rows,
)

random.setstate(_main_rng_state)  # 恢复主随机流：后续各表与历史版本保持一致

# 社区 elder_count 必须等于 t_community 下实际老人数（03_verify.sql V38），
# 所以放在补充批次之后统一回填一次。
emit_elder_count_backfill(elders + extra_elders)

# ============================================================ 3. 家属与监护人
family_rows = []
for i, e in enumerate(elders):
    for k in range(1 if i % 3 else 2):
        family_rows.append(
            f"({q(e['id'])}, {q(cn_name(SURNAME, GIVEN_M + GIVEN_F))}, {k % 5}, "
            f"{q('1' + random.choice('3589') + str(random.randint(100000000, 999999999)))}, "
            f"{1 if k == 0 else 0}, {1 if k == 0 else 0}, "
            f"{q(DISTRICT_NAME[e['comm'][:6]] + '某某路' + str(random.randint(10, 999)) + '号')}, "
            f"{dt(T0)}, {dt(T0)})"
        )
insert(
    "t_family",
    ["elder_id", "name", "relation", "phone", "is_guardian", "is_emergency",
     "address", "created_time", "updated_time"],
    family_rows,
)

# ============================================================ 4. 住址与网格
insert(
    "t_address",
    ["address_id", "elder_id", "community_id", "grid_code", "building", "unit_no",
     "room_no", "lng", "lat", "created_time", "updated_time"],
    [f"({q(e['id'] + f'{i % 100:02d}')}, {q(e['id'])}, {q(e['comm'])}, "
     f"{q('G' + e['comm'][:6] + '-' + e['comm'][8:])}, "
     f"{q(str(random.randint(1, 30)) + '号楼')}, {q(str(random.randint(1, 4)) + '单元')}, "
     f"{q(str(random.randint(101, 1806)) + '室')}, "
     f"{round(121.40 + (i % 40) * 0.004, 6)}, {round(31.18 + (i % 30) * 0.003, 6)}, "
     f"{dt(T0)}, {dt(T0)})"
     for i, e in enumerate(elders)],
)

# ============================================================ 5. 能力评估
assess_rows = []
for i, e in enumerate(elders[:140]):
    ad = min(e["archive"] + timedelta(days=(i * 5) % 300), date(2026, 4, 30))
    aid = f"{e['id'][:6]}{ad.year}{i + 1:04d}"  # 区划 6 + 年度 4 + 序号 4
    adl = random.randint(10, 100)
    iadl = random.randint(10, 100)
    level = 3 if adl < 30 else (2 if adl < 50 else (1 if adl < 70 else 0))
    ts = dt(datetime.combine(ad, datetime.min.time()) + timedelta(hours=10))
    assess_rows.append(
        f"({q(aid)}, {q(e['id'])}, {d(ad)}, {d(ad + timedelta(days=365))}, {adl}, {iadl}, "
        f"{level}, {q(cn_name('陈孙李', ['评估员', '医师', '护士']))}, "
        f"{q('区级评估中心')}, {random.choice([1, 2, 3, 3, 3])}, NULL, {ts}, {ts})"
    )
insert(
    "t_assessment",
    ["assess_id", "elder_id", "assess_date", "next_date", "adl_score", "iadl_score",
     "level", "assessor", "assess_org", "status", "remark", "created_time", "updated_time"],
    assess_rows,
)

# 补充批次的能力评估：新入册时同步做的首次评估。等级与主档 ability_level 一致
# （真实业务里评估结论会写回主档，两边不一致才算缺陷），分值也按等级区间取值。
# 只复用 extra_elders 里已算好的字段，不消耗主随机流。
extra_assess_rows = []
for k, e in enumerate(extra_elders):
    aid = f"{e['id'][:6]}{e['assess'].year}{9001 + k:04d}"  # 序号从 9001 起，避开首批
    ts = dt(datetime.combine(e["assess"], datetime.min.time()) + timedelta(hours=10))
    extra_assess_rows.append(
        f"({q(aid)}, {q(e['id'])}, {d(e['assess'])}, "
        f"{d(e['assess'] + timedelta(days=365))}, {e['adl']}, {e['iadl']}, "
        f"{e['ability']}, {q(e['assessor'])}, {q('区级评估中心')}, 3, "
        f"{q('新入册首次评估')}, {ts}, {ts})"
    )
insert(
    "t_assessment",
    ["assess_id", "elder_id", "assess_date", "next_date", "adl_score", "iadl_score",
     "level", "assessor", "assess_org", "status", "remark", "created_time", "updated_time"],
    extra_assess_rows,
)

# ============================================================ 6. 智能设备
DEVICE_N = 120
devices: list[dict] = []
for i in range(DEVICE_N):
    devices.append({
        "id": f"D{20250000 + i:08d}",
        "elder": elders[i % ELDER_N]["id"],
        "type": (i % 5) + 1,
        "sn": f"SN2025{random.randint(100000, 999999)}{i:03d}",
        "online": 1 if i % 4 else 0,
    })
insert(
    "t_device",
    ["device_id", "elder_id", "device_type", "device_sn", "vendor", "install_date",
     "online_status", "last_online", "battery", "status", "created_time", "updated_time"],
    [f"({q(dv['id'])}, {q(dv['elder'])}, {dv['type']}, {q(dv['sn'])}, "
     f"{q('某某智能科技有限公司')}, {d(date(2025, 6, 1) + timedelta(days=i % 200))}, "
     f"{dv['online']}, {dt(datetime(2026, 4, 20, 8, 0, 0) + timedelta(minutes=i * 7))}, "
     f"{random.randint(20, 100)}, 0, {dt(T0)}, {dt(T0)})"
     for i, dv in enumerate(devices)],
)

# ============================================================ 7. 设备事件（月分区）
event_rows = []
for i in range(150):
    dv = devices[i % DEVICE_N]
    etime = datetime(2025, 12, 1) + timedelta(hours=i * 22)
    payload = '{"rssi": -%d, "battery": %d, "seq": %d}' % (
        random.randint(40, 90), random.randint(20, 100), i + 1,
    )
    event_rows.append(
        f"({q(dv['id'])}, {dt(etime)}, {(i % 6) + 1}, {q(payload)}, {dt(etime)}, {dt(etime)})"
    )
insert(
    "t_device_event",
    ["device_id", "event_time", "event_type", "payload", "created_time", "updated_time"],
    event_rows,
)

# ============================================================ 8. 预警台账
alert_rows = []
for i in range(90):
    e = elders[i % ELDER_N]
    dv = devices[i % DEVICE_N]
    trig = datetime(2025, 12, 3) + timedelta(hours=i * 9)
    manual = i % 9 == 0
    resp = None if i % 5 == 0 else trig + timedelta(minutes=random.randint(2, 40))
    status = 0 if resp is None else (2 if i % 7 else 3)
    alert_rows.append(
        f"({q(('AL' + trig.strftime('%Y%m%d') + f'{i:06d}')[:16])}, {q(e['id'])}, "
        f"{'NULL' if manual else q(dv['id'])}, {(i % 4) + 1}, {(i % 4) + 1}, {dt(trig)}, "
        f"{dt(resp)}, {q(None if resp is None else cn_name('王李张', ['调度员', '网格员']))}, "
        f"{q(None if resp is None else random.choice(['已上门处置，情况稳定', '联系家属确认无碍', '误触报警，已说明', '已转 120 送医']))}, "
        f"{status}, {dt(trig)}, {dt(resp or trig)})"
    )
insert(
    "t_alert",
    ["alert_id", "elder_id", "device_id", "alert_type", "alert_level", "trigger_time",
     "resp_time", "handler", "result", "status", "created_time", "updated_time"],
    alert_rows,
)

# ============================================================ 9. 服务商
PROVIDER_N = 24
providers: list[dict] = []
for i in range(PROVIDER_N):
    providers.append({
        "id": f"P{310000 + i:08d}"[:10],
        "name": PROVIDER_NAMES[i % len(PROVIDER_NAMES)]
                + (f"（{DISTRICT_NAME[DISTRICTS[i % 6]]}分部）" if i >= len(PROVIDER_NAMES) else ""),
        "license": f"SH-LIC-{2020 + i % 6}-{i:04d}",
        "scope": random.choice(["助餐,助浴,助洁", "助医,助行", "助餐,助洁,助急", "助浴,助医,助行,助急"]),
        "rating": round(min(5.0, 3.2 + (i % 10) * 0.17), 2),
        "credit": 100 - (i % 8) * 4,
        "status": 0 if i % 9 else 1,
    })
insert(
    "t_provider",
    ["provider_id", "provider_name", "license_no", "service_scope", "contact_name",
     "contact_phone", "address", "rating", "credit_score", "status",
     "created_time", "updated_time"],
    [f"({q(p['id'])}, {q(p['name'])}, {q(p['license'])}, {q(p['scope'])}, "
     f"{q(cn_name('周吴郑', ['经理', '主任']))}, "
     f"{q('021-' + str(random.randint(60000000, 69999999)))}, "
     f"{q('上海市' + DISTRICT_NAME[DISTRICTS[i % 6]] + '某某路' + str(random.randint(1, 500)) + '号')}, "
     f"{p['rating']}, {p['credit']}, {p['status']}, "
     f"{dt(datetime(2025, 11, 15, 9, 0))}, {dt(datetime(2025, 11, 15, 9, 0))})"
     for i, p in enumerate(providers)],
)

# ============================================================ 10. 服务人员
CAREGIVER_N = 90
caregivers: list[dict] = []
for i in range(CAREGIVER_N):
    caregivers.append({
        "id": f"C{3100000 + i:09d}"[:10],
        "provider": providers[i % PROVIDER_N]["id"],
        "name": cn_name(CAREGIVER_SURNAME, CAREGIVER_GIVEN),
        "gender": "F" if i % 5 else "M",
        "cert_level": (i % 4) + 1,
    })
insert(
    "t_caregiver",
    ["caregiver_id", "provider_id", "name", "gender", "phone", "cert_no",
     "cert_level", "skill_tags", "work_status", "created_time", "updated_time"],
    [f"({q(c['id'])}, {q(c['provider'])}, {q(c['name'])}, {q(c['gender'])}, "
     f"{q('1' + random.choice('3589') + str(random.randint(100000000, 999999999)))}, "
     f"{q('HY' + str(2020 + i % 6) + f'{i:05d}')}, {c['cert_level']}, "
     f"{q(random.choice(['助浴,助洁', '助餐,助行', '助医,助急', '助浴,助医,助餐']))}, "
     f"{i % 4}, {dt(T0)}, {dt(T0)})"
     for i, c in enumerate(caregivers)],
)

# ============================================================ 11. 服务项目
insert(
    "t_service_item",
    ["item_id", "item_name", "category", "unit", "duration", "price",
     "subsidy_ratio", "status", "created_time", "updated_time"],
    [f"({q(iid)}, {q(name)}, {cat}, {q(unit)}, {dur}, {price}, {ratio:.2f}, 0, "
     f"{dt(datetime(2025, 11, 1, 9, 0))}, {dt(datetime(2025, 11, 1, 9, 0))})"
     for iid, name, cat, unit, dur, price, ratio in ITEM_DEFS],
)

# ============================================================ 12. 计费规则（两版本）
RULE_V1, RULE_V2 = "PR20251101", "PR20260101"
rule_rows = []
for ver, eff, factor in ((RULE_V1, date(2025, 11, 1), 1.00), (RULE_V2, date(2026, 1, 1), 1.05)):
    ts = dt(datetime.combine(eff, datetime.min.time()))
    for iid, _name, _cat, _unit, _dur, price, ratio in ITEM_DEFS:
        for stype in (1, 2, 3):
            adj = ratio + (0.10 if stype == 3 else (0.05 if stype == 2 else 0.0))
            rule_rows.append(
                f"({q(ver)}, {q(iid)}, {stype}, {int(round(price * factor))}, "
                f"{min(1.0, adj):.2f}, {d(eff)}, "
                f"{d(date(2025, 12, 31)) if ver == RULE_V1 else 'NULL'}, 0, {ts}, {ts})"
            )
insert(
    "t_price_rule",
    ["rule_version", "item_id", "subsidy_type", "price", "subsidy_ratio",
     "effective_date", "expire_date", "status", "created_time", "updated_time"],
    rule_rows,
)

# ============================================================ 13. 工单
ORDER_N = 220
orders: list[dict] = []
for i in range(ORDER_N):
    base_day = date(2025, 12, 1) + timedelta(days=i % 130)
    plan = datetime.combine(base_day, datetime.min.time()) + timedelta(
        hours=8 + (i % 10), minutes=(i % 4) * 15,
    )
    item = ITEM_DEFS[i % len(ITEM_DEFS)]
    r = i % 20
    status = (5 if r < 10 else 4 if r < 14 else 3 if r < 16
              else random.choice([1, 2]) if r < 18 else 0 if r < 19 else 9)

    assigned = status not in (0, 9)
    started = status in (3, 4, 5)
    finished = status in (4, 5)
    start_t = plan + timedelta(minutes=random.randint(-10, 25)) if started else None
    end_t = (start_t + timedelta(minutes=item[4] + random.randint(-10, 30))) if finished else None

    price, ratio = item[5], item[6]
    subsidy = int(round(price * ratio))
    orders.append({
        "id": f"{plan:%Y%m%d}{i + 1:08d}",
        "elder": elders[i % ELDER_N]["id"], "item": item[0],
        "provider": providers[i % PROVIDER_N]["id"] if assigned else None,
        "caregiver": caregivers[i % CAREGIVER_N]["id"] if assigned else None,
        "plan": plan, "start": start_t, "end": end_t, "status": status,
        "amount": price, "subsidy": subsidy, "self": price - subsidy,
        "rule": RULE_V2 if status == 5 else RULE_V1,
        "source": (i % 4) + 1,
        "cancel": "老人临时住院" if status == 9 else None,
    })
insert(
    "t_order",
    ["order_id", "elder_id", "item_id", "provider_id", "caregiver_id", "plan_time",
     "start_time", "end_time", "status", "amount", "subsidy_amount", "self_amount",
     "rule_version", "source", "creator", "cancel_reason", "created_time", "updated_time"],
    [f"({q(o['id'])}, {q(o['elder'])}, {q(o['item'])}, {q(o['provider'])}, {q(o['caregiver'])}, "
     f"{dt(o['plan'])}, {dt(o['start'])}, {dt(o['end'])}, {o['status']}, "
     f"{o['amount']}, {o['subsidy']}, {o['self']}, {q(o['rule'])}, {o['source']}, "
     f"{q(cn_name('王李张', ['受理员', '调度员']))}, {q(o['cancel'])}, "
     f"{dt(o['plan'])}, {dt(o['end'] or o['start'] or o['plan'])})"
     for o in orders],
)

# ============================================================ 14. 工单轨迹（月分区）
log_rows = []
for o in orders:
    seq = [(1, None, 0, o["plan"])]
    if o["status"] != 0:
        seq.append((2, 0, 1, o["plan"] + timedelta(minutes=5)))
    if o["status"] in (2, 3, 4, 5):
        seq.append((3, 1, 2, o["plan"] + timedelta(minutes=12)))
    if o["start"]:
        seq.append((4, 2, 3, o["start"]))
    if o["end"]:
        seq.append((5, 3, 4, o["end"]))
        seq.append((6, 4, 5, o["end"] + timedelta(minutes=1)))
    if o["status"] == 9:
        seq.append((7, 0, 9, o["plan"] + timedelta(hours=2)))
    for etype, frm, to, etime in seq:
        lng = lat = photo = None
        if etype == 4:
            lng, lat = round(121.40 + random.random() * 0.2, 6), round(31.15 + random.random() * 0.15, 6)
            photo = f"/static/upload/order/{o['id']}_signin.jpg"
        if etype == 5:
            photo = f"/static/upload/order/{o['id']}_signout.jpg"
        log_rows.append(
            f"({q(o['id'])}, {dt(etime)}, {etype}, "
            f"{q(cn_name('王李张', ['调度员', '护理员']))}, "
            f"{'NULL' if frm is None else frm}, {to}, "
            f"{'NULL' if lng is None else lng}, {'NULL' if lat is None else lat}, "
            f"{q(photo)}, NULL, {dt(etime)}, {dt(etime)})"
        )
insert(
    "t_order_log",
    ["order_id", "event_time", "event_type", "operator", "from_status", "to_status",
     "lng", "lat", "photo_url", "remark", "created_time", "updated_time"],
    log_rows,
)


def bill_id_of(order_id: str) -> str:
    return ("BL" + order_id[8:] + order_id[:8])[:16]


# ============================================================ 15. 账单
billed = [o for o in orders if o["status"] in (4, 5)]
insert(
    "t_bill",
    ["bill_id", "order_id", "elder_id", "total_amt", "subsidy_amt", "self_amt",
     "pay_status", "pay_time", "pay_channel", "settle_date", "created_time", "updated_time"],
    [f"({q(bill_id_of(o['id']))}, {q(o['id'])}, {q(o['elder'])}, "
     f"{o['amount']}, {o['subsidy']}, {o['self']}, {1 if o['status'] == 5 else 0}, "
     f"{dt(o['end'] + timedelta(minutes=30)) if o['status'] == 5 else 'NULL'}, "
     f"{random.choice([1, 2, 3]) if o['status'] == 5 else 'NULL'}, "
     f"{d(o['end'].date())}, {dt(o['end'])}, {dt(o['end'])})"
     for o in billed],
)

# ============================================================ 16. 支付流水（仅已结算）
insert(
    "t_payment",
    ["bill_id", "pay_channel", "pay_amt", "trade_no", "pay_time", "status",
     "created_time", "updated_time"],
    [f"({q(bill_id_of(o['id']))}, {ch}, {o['self']}, "
     f"{q('4200' + str(random.randint(10**11, 10**12 - 1)))}, {dt(o['end'] + timedelta(minutes=30))}, "
     f"1, {dt(o['end'] + timedelta(minutes=30))}, {dt(o['end'] + timedelta(minutes=30))})"
     for o in billed if o["status"] == 5
     for ch in [random.choice([1, 2, 3])]],
)

# ============================================================ 17. 补贴台账
insert(
    "t_subsidy",
    ["elder_id", "order_id", "subsidy_type", "subsidy_month", "amount",
     "audit_status", "auditor", "audit_time", "created_time", "updated_time"],
    [f"({q(o['elder'])}, {q(o['id'])}, {random.choice([1, 2, 3])}, "
     f"{q(o['plan'].strftime('%Y-%m'))}, {o['subsidy']}, {random.choice([1, 1, 1, 0])}, "
     f"{q(cn_name('民李', ['政审核员']))}, {dt(o['plan'] + timedelta(days=3))}, "
     f"{dt(o['plan'])}, {dt(o['plan'] + timedelta(days=3))})"
     for o in billed],
)

# ============================================================ 18. 投诉
insert(
    "t_complaint",
    ["complaint_id", "order_id", "elder_id", "complaint_type", "content", "channel",
     "status", "handler", "handle_result", "handle_time", "created_time", "updated_time"],
    [f"({q(('CP' + (o['plan'] + timedelta(days=1)).strftime('%Y%m%d') + f'{i:06d}')[:16])}, "
     f"{q(o['id'])}, {q(o['elder'])}, {(i % 5) + 1}, "
     f"{q(random.choice(['护理员迟到超过 30 分钟', '服务项目与预约不一致', '清洁不彻底，老人不满意', '收费金额与公示不符', '态度生硬，沟通不畅']))}, "
     f"{(i % 4) + 1}, {2 if i % 3 else (1 if i % 2 else 0)}, "
     f"{q(None if not i % 3 else cn_name('王李张', ['客服主管']))}, "
     f"{q(None if not i % 3 else random.choice(['已致歉并补做服务，老人接受', '退还差价，服务商记警告一次', '更换护理员，已回访确认']))}, "
     f"{dt(o['plan'] + timedelta(days=3)) if i % 3 else 'NULL'}, "
     f"{dt(o['plan'] + timedelta(days=1))}, "
     f"{dt(o['plan'] + timedelta(days=3) if i % 3 else o['plan'] + timedelta(days=1))})"
     for i, o in enumerate(orders[:60])],
)

# ============================================================ 19. 回访（含软删除样本）
visit_rows = []
for i, o in enumerate(orders[:100]):
    vt = (o["end"] or o["plan"]) + timedelta(days=1)
    deleted = 1 if i in (0, 1) else 0
    visit_rows.append(
        f"({q(o['id'])}, {q(o['elder'])}, {(i % 3) + 1}, {dt(vt)}, "
        f"{q(cn_name('王李张', ['回访员']))}, {random.choice([3, 4, 4, 5, 5, 5])}, "
        f"{q(random.choice(['服务及时，老人满意', '希望增加上门次数', '护理员态度好', '餐食偏咸，已反馈', '总体满意']))}, "
        f"{deleted}, {dt(vt)}, {dt(vt)}, {dt(vt) if deleted else 'NULL'})"
    )
insert(
    "t_visit",
    ["order_id", "elder_id", "visit_type", "visit_time", "visitor", "satisfaction",
     "visit_result", "is_deleted", "created_time", "updated_time", "deleted_time"],
    visit_rows,
)

# ============================================================ 20. 信用记录
insert(
    "t_credit",
    ["provider_id", "quarter", "score", "order_count", "complaint_count", "on_time_rate",
     "deduct_reason", "rank_no", "created_time", "updated_time"],
    [f"({q(p['id'])}, {q(qtr)}, {p['credit']}, {random.randint(50, 400)}, "
     f"{random.randint(0, 9)}, {round(88 + random.random() * 12, 2)}, "
     f"{q(None if p['credit'] >= 95 else '超时投诉 2 次，扣 4 分')}, {i + 1}, "
     f"{dt(datetime(2026, 4, 1, 10, 0))}, {dt(datetime(2026, 4, 1, 10, 0))})"
     for qtr in ("2025Q4", "2026Q1")
     for i, p in enumerate(providers)],
)

# ============================================================ 21. 监管检查（含软删除样本）
sup_rows = []
for i in range(40):
    p = providers[i % PROVIDER_N]
    cd = date(2025, 12, 1) + timedelta(days=(i * 4) % 120)
    res = 0 if i % 4 else (1 if i % 8 else 2)
    deleted = 1 if i == 39 else 0
    ts = dt(datetime.combine(cd, datetime.min.time()))
    sup_rows.append(
        f"({q(p['id'])}, {(i % 4) + 1}, {d(cd)}, {q(cn_name('民李王', ['监管员', '检查员']))}, "
        f"{res}, {q(None if res == 0 else random.choice(['服务记录不完整', '护理员证书过期未更新', '服务照片缺失较多', '收费标准未上墙公示']))}, "
        f"{'NULL' if res == 0 else d(cd + timedelta(days=30))}, "
        f"{2 if res == 0 else (1 if i % 3 else 0)}, {deleted}, {ts}, {ts}, "
        f"{ts if deleted else 'NULL'})"
    )
insert(
    "t_supervision",
    ["provider_id", "check_type", "check_date", "inspector", "result", "issue_desc",
     "rectify_date", "status", "is_deleted", "created_time", "updated_time", "deleted_time"],
    sup_rows,
)

# ============================================================ 输出
HEADER = """-- =============================================================================
-- 居家养老智慧服务管理系统 —— 测试数据
--
-- 由 gen_test_data.py 生成（random.seed = 20260101，可重复生成）。
-- 前置条件：已执行 01_schema.sql 建表。
--
-- 数据勾稽不变量（由 tests/eldercare/test_data_integrity_mysql.py 在真库上回归）
--   * t_order.amount = subsidy_amount + self_amount
--   * t_bill.total_amt = subsidy_amt + self_amt，且与所属工单金额一致
--   * 仅 status IN (4,5) 的工单生成账单；仅 status = 5 的账单标记已付并生成支付流水
--   * status IN (3,4,5) 的工单有签到轨迹；status IN (4,5) 的有签退轨迹
--   * 所有外键只引用本文件已插入的父行
--   * t_order_log / t_device_event 的 event_time 落在已建分区（2025-12 至 2026-04）
-- =============================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
"""

FOOTER = """
SET FOREIGN_KEY_CHECKS = 1;

-- 数据量核对（执行后应看到每张表的实际行数）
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
"""

OUT.write_text(HEADER + "\n".join(lines) + FOOTER, encoding="utf-8")

total = sum(ROW_COUNT.values())
print(f"已生成 {OUT}")
for tbl, n in sorted(ROW_COUNT.items(), key=lambda kv: -kv[1]):
    print(f"  {tbl:20s} {n:6d}")
print(f"业务数据总行数：{total}（{len(ROW_COUNT)} 张表）")
