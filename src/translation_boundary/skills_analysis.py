"""
skills_analysis.py —— 翻译技巧标注分析模块

功能说明
--------
本模块读取人工标注的翻译技巧与错误数据（TranslationSkill.xlsx），
对 12 位译员（3 位人类 + 9 个 AI 模型版本）使用的翻译技巧进行频次统计，
并生成以下输出：

  [数据表格]
    - Data/translation_skills_analysis.xlsx（含技巧频次、译员汇总、技巧明细三个工作表）

  [可视化图形]（全部采用英文标签，保存至 Figures_en/）
    - Fig.01  翻译技巧分布饼图（Pie Chart）
    - Fig.02  各译员翻译技巧总量柱状图
    - Fig.03  各译员翻译错误对比分组柱状图
    - Fig.04  各译员翻译技巧细目分组柱状图

参考文献
---------
熊兵. (2014). 翻译研究中的概念混淆——以"翻译策略"、"翻译方法"
    和"翻译技巧"为例. 中国翻译, (3), 82–88.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

from .config import (
    DATA_DIR,
    FIGURE_DIR,
    SKILLS_FILE,
    SKILLS_SHEET,
    SKILLS_OUTPUT,
    TRANSLATORS,
    SKILL_COL_START,
    ERROR_COL_START,
    COL_SPAN,
    SKILL_TYPES,
    SKILL_CN_TO_EN,
)


# ======================================================================
# 1. 数据加载（Data Loading）
# ======================================================================

df = pd.read_excel(SKILLS_FILE, sheet_name=SKILLS_SHEET, header=0)
print(f"[数据加载] 已读取 {len(df)} 条语句记录，来自 {SKILLS_FILE}")

# 计算每位译员技巧列和错误列在 Excel 中的实际列索引
skill_cols = [SKILL_COL_START + i * COL_SPAN for i in range(12)]
error_cols = [ERROR_COL_START + i * COL_SPAN for i in range(12)]


# ======================================================================
# 2. 数据聚合（Data Aggregation）
# ======================================================================

all_skills: list[str] = []                           # 全部技巧标注（用于整体频次统计）
translator_skill_counts: dict[str, int] = {t: 0 for t in TRANSLATORS}          # 各译员技巧总数
translator_errors: dict[str, dict[str, int]] = {                                # 各译员错误数
    t: {"Mistranslation": 0, "Omission": 0} for t in TRANSLATORS
}
translator_skill_details: dict[str, dict[str, int]] = {                        # 各译员各技巧细目
    t: {s: 0 for s in SKILL_TYPES} for t in TRANSLATORS
}

for idx, trans in enumerate(TRANSLATORS):
    # ---- 处理技巧列 ----
    skill_series = df.iloc[:, skill_cols[idx]].dropna()
    for cell in skill_series:
        if isinstance(cell, str):
            # 一个单元格可能包含多个技巧（用逗号分隔）
            skills = [s.strip() for s in cell.split(",") if s.strip()]
            for s in skills:
                s_en = SKILL_CN_TO_EN.get(s, s)  # 中文技巧名 → 英文
                all_skills.append(s_en)
                translator_skill_counts[trans] += 1
                if s_en in translator_skill_details[trans]:
                    translator_skill_details[trans][s_en] += 1
                else:
                    translator_skill_details[trans][s_en] = 1

    # ---- 处理错误列 ----
    err_series = df.iloc[:, error_cols[idx]].dropna()
    for cell in err_series:
        if isinstance(cell, str):
            if "错译" in cell:
                translator_errors[trans]["Mistranslation"] += 1
            if "漏译" in cell:
                translator_errors[trans]["Omission"] += 1


# ======================================================================
# 3. 结果输出至 Excel（Export Summary Tables）
# ======================================================================

# 3a. 技巧频次表：所有译员使用的技巧按频次降序排列
skill_freq = (
    pd.Series(all_skills)
    .value_counts()
    .reset_index()
)
skill_freq.columns = ["Technique", "Frequency"]

# 3b. 译员汇总表：各译员的技巧总量、错译数、漏译数
stats_rows = []
for t in TRANSLATORS:
    stats_rows.append({
        "Translator": t,
        "Total_Skills": translator_skill_counts[t],
        "Mistranslations": translator_errors[t]["Mistranslation"],
        "Omissions": translator_errors[t]["Omission"],
    })
stats_df = pd.DataFrame(stats_rows)

# 3c. 技巧细目表：各译员使用各类技巧的详细频次
detail_rows = []
for t in TRANSLATORS:
    row: dict[str, int | str] = {"Translator": t}
    row.update(translator_skill_details[t])
    detail_rows.append(row)
detail_df = pd.DataFrame(detail_rows)

# 写入 Excel 文件（三个工作表）
with pd.ExcelWriter(SKILLS_OUTPUT, engine="openpyxl") as writer:
    skill_freq.to_excel(writer, sheet_name="Skill Frequency", index=False)
    stats_df.to_excel(writer, sheet_name="Translator Summary", index=False)
    detail_df.to_excel(writer, sheet_name="Skill Detail", index=False)

print(f"[导出完成] 汇总表已保存至：{SKILLS_OUTPUT}")


# ======================================================================
# 4. 可视化图形生成（Figures, English Labels）
# ======================================================================

# ---- 全局绘图参数设置 ----
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False


# ------------------------------------------------------------------
# Fig.01 —— 翻译技巧分布饼图
# 展示全部译员所使用的翻译技巧的整体比例分布
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 8))
colors = plt.cm.Set3(np.linspace(0, 1, len(skill_freq)))
wedges, texts, autotexts = ax.pie(
    skill_freq["Frequency"],
    labels=skill_freq["Technique"],
    autopct="%1.1f%%",
    startangle=90,
    colors=colors,
    pctdistance=0.85,
)
ax.set_title(
    "Fig.01  Distribution of Translation Techniques",
    fontsize=14,
    pad=20,
)
fig.savefig(FIGURE_DIR / "fig01_skills_pie.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.01 翻译技巧分布饼图 → fig01_skills_pie.png")


# ------------------------------------------------------------------
# Fig.02 —— 各译员翻译技巧总量柱状图
# 横向比较 12 位译员/模型版本使用的翻译技巧总频次
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 5))
bars = ax.bar(
    stats_df["Translator"],
    stats_df["Total_Skills"],
    color="steelblue",
    edgecolor="black",
)
ax.set_xlabel("Translator", fontsize=11)
ax.set_ylabel("Total Skill Count", fontsize=11)
ax.set_title(
    "Fig.02  Total Translation Techniques by Translator",
    fontsize=13,
)
ax.tick_params(axis="x", rotation=45)
# 在柱顶标注具体数值
for bar, val in zip(bars, stats_df["Total_Skills"]):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 0.5,
        str(val),
        ha="center",
        va="bottom",
        fontsize=8,
    )
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig02_skills_total.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.02 各译员技巧总量柱状图 → fig02_skills_total.png")


# ------------------------------------------------------------------
# Fig.03 —— 翻译错误对比分组柱状图
# 分"错译"（Mistranslation）与"漏译"（Omission）两类，
# 比较各译员的翻译错误数量
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 5))
x = np.arange(len(TRANSLATORS))
width = 0.35
mist_vals = stats_df["Mistranslations"].tolist()
omis_vals = stats_df["Omissions"].tolist()

ax.bar(
    x - width / 2, mist_vals, width,
    label="Mistranslation", color="salmon", edgecolor="black",
)
ax.bar(
    x + width / 2, omis_vals, width,
    label="Omission", color="lightblue", edgecolor="black",
)
ax.set_xlabel("Translator", fontsize=11)
ax.set_ylabel("Error Count", fontsize=11)
ax.set_title("Fig.03  Translation Errors by Translator", fontsize=13)
ax.set_xticks(x)
ax.set_xticklabels(TRANSLATORS, rotation=45, ha="right")
ax.legend()

# 柱顶数值标注
for i, (m, o) in enumerate(zip(mist_vals, omis_vals)):
    if m > 0:
        ax.text(i - width / 2, m + 0.1, str(m), ha="center", va="bottom", fontsize=8)
    if o > 0:
        ax.text(i + width / 2, o + 0.1, str(o), ha="center", va="bottom", fontsize=8)

fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig03_errors_comparison.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.03 翻译错误对比图 → fig03_errors_comparison.png")


# ------------------------------------------------------------------
# Fig.04 —— 翻译技巧细目分组柱状图
# 按五种翻译技巧（转换、增译、合译、分译、减译）分组，
# 展示各译员的使用偏好差异
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(12, 6))
x = np.arange(len(TRANSLATORS))
width = 0.15
n_skills = len(SKILL_TYPES)
palette = plt.cm.tab10(np.linspace(0, 1, n_skills))

for i, sk in enumerate(SKILL_TYPES):
    vals = [translator_skill_details[t][sk] for t in TRANSLATORS]
    offset = (i - n_skills / 2 + 0.5) * width
    ax.bar(x + offset, vals, width, label=sk, color=palette[i], edgecolor="black")

ax.set_xlabel("Translator", fontsize=11)
ax.set_ylabel("Count", fontsize=11)
ax.set_title(
    "Fig.04  Breakdown of Translation Techniques by Translator",
    fontsize=13,
)
ax.set_xticks(x)
ax.set_xticklabels(TRANSLATORS, rotation=45, ha="right")
ax.legend(loc="upper right")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig04_skills_breakdown.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.04 翻译技巧细目图 → fig04_skills_breakdown.png")


print("\n[完成] skills_analysis.py 执行完毕，共生成 1 个 Excel 文件 + 4 张图形。")
