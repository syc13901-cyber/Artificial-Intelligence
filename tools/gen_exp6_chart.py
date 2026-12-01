# -*- coding: utf-8 -*-
"""实验六：生成“升级前后版本与公告受影响区间对照图”（彩色，matplotlib）。

在 D:\\forcollege\\ai 下运行：python gen_exp6_chart.py
输出 exp6_results/exp6_versions_chart.png（数值与 exp6_results/summary.json 一致）。
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False

OUT = Path("exp6_results")
summary = json.loads((OUT / "summary.json").read_text(encoding="utf-8"))

# ---- 公告 A：CVE-2023-30861（Flask）----
FLASK_TICKS = ["2.2.0", "2.2.4", "2.2.5", "2.3.0", "2.3.1", "2.3.2",
               "2.3.3", "3.0.3"]
FLASK_BANDS = [("2.2.0", "2.2.5"), ("2.3.0", "2.3.2")]   # <2.2.5 与 [2.3.0, 2.3.2)
FLASK_PATCH = ["2.2.5", "2.3.2"]
FLASK_BEFORE, FLASK_AFTER = "2.2.4", "3.0.3"

# ---- 公告 B：CVE-2024-34069（Werkzeug）----
WZ_TICKS = ["2.2.3", "2.3.8", "3.0.0", "3.0.1", "3.0.3"]
WZ_BANDS = [("2.2.3", "3.0.3")]                          # <3.0.3
WZ_PATCH = ["3.0.3"]
WZ_BEFORE, WZ_AFTER = "2.2.3", "3.0.3"

C_AFFECT = "#FDECEA"   # 受影响区间底色（浅红）
C_EDGE = "#E74C3C"     # 命中标记
C_SAFE = "#27AE60"     # 未命中标记
C_PATCH = "#2471A3"    # 修复版本虚线


def draw_panel(ax, ticks, bands, patches, before, after, pkg, cve):
    xs = list(range(len(ticks)))
    for lo, hi in bands:
        i0, i1 = ticks.index(lo), ticks.index(hi)
        if i0 == 0:  # 区间形如 "< hi"：受影响范围早于图中最早刻度，延伸到轴左缘
            i0 = -0.35
        ax.axvspan(i0, i1, color=C_AFFECT, zorder=0)
    for p in patches:
        ax.axvline(ticks.index(p), color=C_PATCH, ls="--", lw=1.2,
                   alpha=0.85, zorder=1)
    ax.plot(xs, [0] * len(xs), color="#95A5A6", lw=3, zorder=2,
            solid_capstyle="round")
    ax.set_xticks(xs)
    ax.set_xticklabels(ticks, fontsize=10)
    ax.set_yticks([])
    ax.set_ylim(-0.9, 1.25)
    ax.set_xlim(-0.35, len(ticks) - 0.65)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    # 命中 / 未命中标记
    ax.scatter([ticks.index(before)], [0], s=110, color=C_EDGE, zorder=4)
    ax.scatter([ticks.index(after)], [0], s=110, color=C_SAFE, zorder=5)
    ax.annotate(f"升级前 {pkg} {before}\n命中受影响区间",
                xy=(ticks.index(before), 0), xytext=(ticks.index(before), 0.82),
                ha="center", fontsize=9.5, color=C_EDGE,
                arrowprops=dict(arrowstyle="-", color=C_EDGE, lw=1))
    note_after = ("未命中（恰为首个\n修复版本）" if after in patches
                  else "未命中（高于全部修复版本）")
    ax_after = (ticks.index(after) - 1.15 if after in patches
                else min(ticks.index(after) + 0.35, len(ticks) - 1.2))
    ax.annotate(f"升级后 {pkg} {after}\n{note_after}",
                xy=(ticks.index(after), 0), xytext=(ax_after, 0.58),
                ha="center", fontsize=9.5, color=C_SAFE,
                arrowprops=dict(arrowstyle="-", color=C_SAFE, lw=1))
    for p in patches:
        ax.text(ticks.index(p), -0.62, f"修复\n{p}", ha="center",
                fontsize=9, color=C_PATCH)
    ax.set_title(f"{cve}｜{pkg} 受影响区间（浅红）与实测快照版本", fontsize=11)


fig, axes = plt.subplots(2, 1, figsize=(9.8, 5.0), dpi=150)
draw_panel(axes[0], FLASK_TICKS, FLASK_BANDS, FLASK_PATCH,
           FLASK_BEFORE, FLASK_AFTER, "Flask", "CVE-2023-30861")
draw_panel(axes[1], WZ_TICKS, WZ_BANDS, WZ_PATCH,
           WZ_BEFORE, WZ_AFTER, "Werkzeug", "CVE-2024-34069")
fig.suptitle("升级前后依赖快照 vs 官方公告受影响区间（人工排查示意，实测数据）",
             fontsize=13, y=0.99)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(OUT / "exp6_versions_chart.png", bbox_inches="tight",
            facecolor="white")
print("saved", OUT / "exp6_versions_chart.png")
