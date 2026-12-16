"""生成「测试数据行数分布」配图。

运行： python diagrams/chart_row_counts.py
输出： images/row-counts.png

配色说明：三个业务域用三色区分（默认分类色板前 3 槽，全对验证通过），
每根柱子直接标注行数 —— 既满足「对比度不足时需可见标签」的替代要求，
也免去读者在图例与柱子之间来回对照。
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "images" / "row-counts.png"

# 中文字体：Windows 自带微软雅黑，缺失时回退到黑体
for name in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC"):
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

# (表名, 行数, 业务域)
DATA = [
    ("t_order_log", 1116, "服务域"),
    ("t_order", 220, "服务域"),
    ("t_family", 314, "老人域"),
    ("t_elder", 260, "老人域"),
    ("t_address", 260, "老人域"),
    ("t_bill", 154, "供给与资金域"),
    ("t_subsidy", 154, "供给与资金域"),
    ("t_device_event", 150, "老人域"),
    ("t_assessment", 240, "老人域"),
    ("t_device", 120, "老人域"),
    ("t_payment", 110, "供给与资金域"),
    ("t_visit", 100, "服务域"),
    ("t_alert", 90, "老人域"),
    ("t_caregiver", 90, "供给与资金域"),
    ("t_price_rule", 72, "服务域"),
    ("t_complaint", 60, "服务域"),
    ("t_community", 54, "老人域"),
    ("t_credit", 48, "供给与资金域"),
    ("t_supervision", 40, "供给与资金域"),
    ("t_provider", 24, "供给与资金域"),
    ("t_service_item", 12, "服务域"),
]

# 默认分类色板前 3 槽（蓝 / 橙 / 青），all-pairs 校验通过
COLORS = {"老人域": "#257de0", "服务域": "#f47230", "供给与资金域": "#00b894"}
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e3e3e3"

rows = sorted(DATA, key=lambda r: r[1])  # 升序 → 最大的在最上方
labels = [r[0] for r in rows]
values = [r[1] for r in rows]
colors = [COLORS[r[2]] for r in rows]

fig, ax = plt.subplots(figsize=(9.2, 7.4), dpi=150)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

bars = ax.barh(labels, values, color=colors, height=0.62, zorder=3)

# 直接标注数值，省掉读者对照坐标轴
for bar, value in zip(bars, values):
    ax.text(
        bar.get_width() + 8, bar.get_y() + bar.get_height() / 2,
        f"{value:,}", va="center", ha="left",
        fontsize=9, color=TEXT_PRIMARY, zorder=4,
    )

ax.set_xlim(0, max(values) * 1.12)
ax.set_xlabel("行数（02_test_data.sql）", fontsize=10, color=TEXT_SECONDARY, labelpad=8)
ax.set_title(
    "图 7  测试数据行数分布（21 张表，合计 3,688 行）",
    fontsize=13, color=TEXT_PRIMARY, pad=14, loc="left",
)
ax.tick_params(axis="y", labelsize=9.5, colors=TEXT_PRIMARY, length=0)
ax.tick_params(axis="x", labelsize=9, colors=TEXT_SECONDARY, length=0)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(GRID)
ax.grid(axis="x", color=GRID, linewidth=0.9, zorder=0)
ax.set_axisbelow(True)

# 图例：三个业务域，放在右上角空白处
handles = [
    plt.Rectangle((0, 0), 1, 1, color=COLORS[d])
    for d in ("老人域", "服务域", "供给与资金域")
]
ax.legend(
    handles, ["老人域", "服务域", "供给与资金域"],
    frameon=False, fontsize=9, loc="lower right", ncol=1,
    labelcolor=TEXT_PRIMARY, handlelength=1.1, handleheight=0.8,
)

fig.text(
    0.01, 0.012,
    "数据来源：sql/gen_test_data.py（random.seed(20260101) 可复现）"
    "　·　行数由 tests/eldercare/test_data_integrity_mysql.py 在真库上钉住",
    fontsize=8, color=TEXT_SECONDARY,
)

fig.tight_layout(rect=(0, 0.02, 1, 1))
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, facecolor="white")
print(f"written: {OUT}")
