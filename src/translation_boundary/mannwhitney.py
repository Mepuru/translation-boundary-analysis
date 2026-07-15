"""
mannwhitney.py —— 非参数统计检验与效应量分析模块

功能说明
--------
本模块对翻译文本的词性比例进行统计推断，检验人类译者和 AI 译者
在各词性使用上是否存在显著差异。具体流程包括：

  1. 基于 jieba 对每条翻译语句进行词性标注，计算四种特定词性
     （并列连词、连词、语气助词、代词）在每条语句中的占比。
  2. 对"人类"组分别与每个 AI 模型组进行曼-惠特尼 U 检验
     （Mann-Whitney U Test），比较两组分布的位置差异。
  3. 计算 Cliff's delta 效应量，量化差异幅度。
  4. 显著性标记约定：* p < 0.05, ** p < 0.01, *** p < 0.001

输出数据
--------
  - Data/effect_size_results.xlsx（含"效应量"、"描述统计"、"样本比例"三个工作表）

输出图形（全部采用英文标签，保存至 Figures_en/）
  - Fig.09  Cliff's delta 效应量柱状图
  - Fig.10  效应量热力图（Cliff's delta）
  - Fig.11  Mann-Whitney U 检验 p 值柱状图
  - Fig.12  显著性热力图（-log10 p-value）
  - Fig.13  词性比例分布箱线图

统计方法说明
-------------
曼-惠特尼 U 检验是独立样本非参数检验，不要求数据满足正态分布
或方差齐性，适用于比较两组独立样本的中位数差异。

Cliff's delta 是一种非参数效应量指标，取值范围 [-1, 1]，其解释
标准参照 Romano et al. (2006)：
  |δ| < 0.147  →  negligible（可忽略）
  |δ| < 0.33   →  small（小）
  |δ| < 0.474  →  medium（中）
  |δ| ≥ 0.474  →  large（大）

参考文献
---------
Cliff, N. (1993). Dominance statistics: Ordinal analyses to answer
    ordinal questions. Psychological Bulletin, 114(3), 494–509.
Romano, J., Kromrey, J. D., Coraggio, J., & Skowronek, J. (2006).
    Appropriate statistics for ordinal level data. In CARME 2006.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from collections import Counter
from scipy.stats import mannwhitneyu
import jieba.posseg as pseg

from .config import (
    DATA_DIR,
    FIGURE_DIR,
    SKILLS_FILE,
    SKILLS_SHEET,
    TRANSLATOR_GROUPS,
    TARGET_POS,
)


# ══════════════════════════════════════════════════════════════════════
# 1. 数据加载（Data Loading）
# ══════════════════════════════════════════════════════════════════════

df = pd.read_excel(SKILLS_FILE, sheet_name=SKILLS_SHEET, header=0)
print(f"[数据加载] 已读取 {len(df)} 条语句记录")

# Excel 中文列名 → （分组, 副版本）映射
CN_TRANSLATOR_MAP: dict[str, tuple[str, str]] = {
    "人类A译本":   ("Human", "A"),
    "人类B译本":   ("Human", "B"),
    "人类C译本":   ("Human", "C"),
    "豆包A译本":   ("Doubao", "A"),
    "豆包B译本":   ("Doubao", "B"),
    "豆包C译本":   ("Doubao", "C"),
    "千问A译本":   ("Qwen", "A"),
    "千问B译本":   ("Qwen", "B"),
    "千问C译本":   ("Qwen", "C"),
    "DeepseekA译本": ("DeepSeek", "A"),
    "DeepseekB译本": ("DeepSeek", "B"),
    "DeepseekC译本": ("DeepSeek", "C"),
}

# 选择用于统计检验的译本（遵循原始研究设计）
# 人类组取 A 版本，AI 组统一取 C 版本（不同提示词条件下的"最优"版本）
SELECTED: dict[str, tuple[str, ...]] = {
    "Human":   ("人类A译本",),
    "Doubao":  ("豆包C译本",),
    "Qwen":    ("千问C译本",),
    "DeepSeek": ("DeepseekC译本",),
}


# ══════════════════════════════════════════════════════════════════════
# 2. 逐句词性比例提取（Per-Sentence POS Ratio Extraction）
# ══════════════════════════════════════════════════════════════════════

def get_pos_counts(text: str) -> tuple[Counter, int]:
    """对单条文本进行词性标注，返回词性频次计数与总词数。

    参数
    ----------
    text : str
        待分析的翻译文本。

    返回
    -------
    tuple[Counter, int]
        (词性频次计数器, 总词数（排除标点）)
    """
    counter: Counter = Counter()
    total = 0
    for _word, flag in pseg.cut(text):
        if flag in ("x", "w"):  # 排除未知词性和标点符号
            continue
        counter[flag] += 1
        total += 1
    return counter, total


# 研究关注的四种词性标签及其英文名称
target_tags: list[str] = list(TARGET_POS.keys())       # ["ul", "c", "uj", "r"]
pos_en_names: list[str] = list(TARGET_POS.values())    # 英文名称

# 构建逐句词性比例表
sample_rows: list[dict[str, float | str]] = []

for group_name, (col_cn,) in SELECTED.items():
    for cell in df[col_cn].dropna():
        text = cell.strip()
        if not text:
            continue
        counts, total = get_pos_counts(text)
        row: dict[str, float | str] = {"Group": group_name, "Total_Words": total}
        for tag, en_name in zip(target_tags, pos_en_names):
            row[en_name] = counts.get(tag, 0) / total if total > 0 else 0.0
        sample_rows.append(row)

df_samples = pd.DataFrame(sample_rows)
print(f"[样本提取] 共提取 {len(df_samples)} 条语句的词性比例数据")


# ══════════════════════════════════════════════════════════════════════
# 3. 曼-惠特尼 U 检验与 Cliff's delta 计算
# ══════════════════════════════════════════════════════════════════════

def cliff_delta(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """计算 Cliff's delta 效应量及其伴随 p 值。

    Cliff's delta 定义为 P(x > y) - P(x < y)，是衡量两组非配对
    数据之间差异幅度的非参数指标。

    参数
    ----------
    x, y : np.ndarray
        两组独立样本数据。

    返回
    -------
    tuple[float, float]
        (delta 值, Mann-Whitney U 检验的 p 值)
    """
    n1, n2 = len(x), len(y)
    u_stat, p_value = mannwhitneyu(x, y, alternative="two-sided")
    delta = (2 * u_stat) / (n1 * n2) - 1
    return delta, p_value


def interpret_delta(d: float) -> str:
    """对 Cliff's delta 绝对值进行效应量等级解释。

    参照 Romano et al. (2006) 的建议阈值。

    参数
    ----------
    d : float
        Cliff's delta 值。

    返回
    -------
    str
        效应量等级标签："Negligible" / "Small" / "Medium" / "Large"
    """
    ad = abs(d)
    if ad < 0.147:
        return "Negligible"
    elif ad < 0.33:
        return "Small"
    elif ad < 0.474:
        return "Medium"
    else:
        return "Large"


# 提取人类组数据作为参照基准
human_samples = df_samples[df_samples["Group"] == "Human"]

results: list[dict[str, str | float]] = []

for en_name in pos_en_names:
    h_vals: np.ndarray = human_samples[en_name].values
    row: dict[str, str | float] = {"POS": en_name}
    for ai_group in ["Doubao", "Qwen", "DeepSeek"]:
        ai_vals: np.ndarray = (
            df_samples[df_samples["Group"] == ai_group][en_name].values
        )
        delta, p = cliff_delta(h_vals, ai_vals)
        row[f"delta_{ai_group}"] = delta
        row[f"pval_{ai_group}"] = p
        row[f"effect_{ai_group}"] = interpret_delta(delta)
    results.append(row)

df_results = pd.DataFrame(results)

# 描述性统计（各词性 × 各组）
desc_rows: list[dict[str, str | float]] = []
for en_name in pos_en_names:
    for g in ["Human", "Doubao", "Qwen", "DeepSeek"]:
        vals = df_samples[df_samples["Group"] == g][en_name].values
        desc_rows.append({
            "Group": g,
            "POS": en_name,
            "N": len(vals),
            "Mean": float(vals.mean()),
            "SD": float(vals.std()),
            "Median": float(np.median(vals)),
        })
df_desc = pd.DataFrame(desc_rows)

# 保存至 Excel
with pd.ExcelWriter(DATA_DIR / "effect_size_results.xlsx", engine="openpyxl") as writer:
    df_results.to_excel(writer, sheet_name="Effect_Sizes", index=False)
    df_desc.to_excel(writer, sheet_name="Descriptive_Stats", index=False)
    df_samples.to_excel(writer, sheet_name="Sample_Ratios", index=False)

print(f"[导出完成] 统计结果已保存至：{DATA_DIR / 'effect_size_results.xlsx'}")
print("\n── 效应量汇总（Cliff's delta）──")
print(df_results.to_string(index=False))


# ══════════════════════════════════════════════════════════════════════
# 4. 可视化图形生成（Figures, English Labels）
# ══════════════════════════════════════════════════════════════════════

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

n_pos = len(pos_en_names)       # 词性种类数
x = np.arange(n_pos)            # x 轴位置
bar_width = 0.25                # 柱宽

AI_GROUPS = ["Doubao", "Qwen", "DeepSeek"]
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c"]


def sig_star(p: float) -> str:
    """将 p 值转换为显著性星标。

    参数
    ----------
    p : float
        Mann-Whitney U 检验的 p 值。

    返回
    -------
    str
        "***" (p < 0.001), "**" (p < 0.01), "*" (p < 0.05), "ns" (不显著)
    """
    if p < 0.001:
        return "***"
    elif p < 0.01:
        return "**"
    elif p < 0.05:
        return "*"
    return "ns"


# ------------------------------------------------------------------
# Fig.09 —— Cliff's delta 效应量柱状图
# 展示人类组与各 AI 模型组在各词性上的效应量方向与幅度
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 5))

for i, ai in enumerate(AI_GROUPS):
    deltas = df_results[f"delta_{ai}"].values
    pvals = df_results[f"pval_{ai}"].values
    bars = ax.bar(
        x + i * bar_width, deltas, width=bar_width,
        label=ai, color=COLORS[i],
    )
    for bar, p in zip(bars, pvals):
        star = sig_star(p)
        if star != "ns":
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.03, star,
                ha="center", va="bottom", fontsize=10, fontweight="bold",
            )

ax.axhline(y=0, color="black", linestyle="--", linewidth=0.8)
ax.set_xticks(x + bar_width)
ax.set_xticklabels(pos_en_names, rotation=15)
ax.set_ylabel("Cliff's delta", fontsize=11)
ax.set_title("Fig.09  Cliff's Delta: Human vs AI Models", fontsize=13)
ax.legend()
ax.grid(axis="y", linestyle="--", alpha=0.5)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig09_effect_size_barplot.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.09 效应量柱状图 → fig09_effect_size_barplot.png")


# ------------------------------------------------------------------
# Fig.10 —— 效应量热力图（Cliff's delta）
# 以热力图矩阵形式呈现效应量符号及大小，并标注显著性
# ------------------------------------------------------------------
delta_matrix = np.array([
    df_results[f"delta_{ai}"].values for ai in AI_GROUPS
])
p_matrix = np.array([
    df_results[f"pval_{ai}"].values for ai in AI_GROUPS
])

fig, ax = plt.subplots(figsize=(8, 4))
im = ax.imshow(delta_matrix, cmap="RdBu_r", vmin=-0.8, vmax=0.8, aspect="auto")
fig.colorbar(im, label="Cliff's delta")
ax.set_xticks(range(n_pos))
ax.set_xticklabels(pos_en_names, rotation=45)
ax.set_yticks(range(len(AI_GROUPS)))
ax.set_yticklabels(AI_GROUPS)

# 在热力格中标注数值和显著性
for i in range(len(AI_GROUPS)):
    for j in range(n_pos):
        d = delta_matrix[i, j]
        p = p_matrix[i, j]
        star = sig_star(p)
        text = f"{d:.2f}{star}"
        ax.text(
            j, i, text, ha="center", va="center",
            color="white" if abs(d) > 0.5 else "black",
            fontsize=9,
        )

ax.set_title("Fig.10  Effect Size Heatmap (Cliff's delta)", fontsize=13)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig10_effect_size_heatmap.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.10 效应量热力图 → fig10_effect_size_heatmap.png")


# ------------------------------------------------------------------
# Fig.11 —— p 值柱状图
# 展示各比较组的显著性水平，红色虚线标记 α = 0.05 阈值
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 5))

for i, ai in enumerate(AI_GROUPS):
    pvals = df_results[f"pval_{ai}"].values
    bars = ax.bar(
        x + i * bar_width, pvals, width=bar_width,
        label=ai, color=COLORS[i],
    )
    for bar, p in zip(bars, pvals):
        star = sig_star(p)
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.02, star,
            ha="center", va="bottom",
            fontsize=10 if star != "ns" else 9,
            fontweight="bold" if star != "ns" else "normal",
            color="black" if star != "ns" else "gray",
        )

ax.axhline(y=0.05, color="red", linestyle="--", linewidth=1, label="p=0.05 threshold")
ax.set_xticks(x + bar_width)
ax.set_xticklabels(pos_en_names, rotation=15)
ax.set_ylabel("p-value", fontsize=11)
ax.set_title("Fig.11  P-values of Mann-Whitney U Tests", fontsize=13)
ax.legend()
ax.grid(axis="y", linestyle="--", alpha=0.5)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig11_pvalue_barplot.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.11 p值柱状图 → fig11_pvalue_barplot.png")


# ------------------------------------------------------------------
# Fig.12 —— 显著性热力图（-log10 p-value）
# 经 -log10 转换后，数值越大表示显著性越高
# ------------------------------------------------------------------
def neg_log10(p: float) -> float:
    """将 p 值转换为 -log10 尺度，便于热力图可视化。

    参数
    ----------
    p : float
        原始 p 值。

    返回
    -------
    float
        -log10(p)，若 p = 0 则返回 10（防止除零）。
    """
    return -np.log10(p) if p > 0 else 10.0


neglog_matrix = np.vectorize(neg_log10)(p_matrix)

fig, ax = plt.subplots(figsize=(8, 4))
im = ax.imshow(neglog_matrix, cmap="Reds", aspect="auto", vmin=0, vmax=3)
fig.colorbar(im, label="-log10(p-value)")
ax.set_xticks(range(n_pos))
ax.set_xticklabels(pos_en_names, rotation=45)
ax.set_yticks(range(len(AI_GROUPS)))
ax.set_yticklabels(AI_GROUPS)

for i in range(len(AI_GROUPS)):
    for j in range(n_pos):
        p = p_matrix[i, j]
        star = sig_star(p)
        text = f"{p:.4f}\n{star}" if star != "ns" else f"{p:.4f}\nns"
        ax.text(
            j, i, text, ha="center", va="center",
            color="white" if neglog_matrix[i, j] > 1.5 else "black",
            fontsize=9,
        )

ax.set_title("Fig.12  Significance Heatmap (-log10 p-value)", fontsize=13)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig12_pvalue_heatmap.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.12 显著性热力图 → fig12_pvalue_heatmap.png")


# ------------------------------------------------------------------
# Fig.13 —— 词性比例分布箱线图
# 以箱线图展示四种词性比例在四个译员组中的分布形态
# ------------------------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(12, 10))
axes = axes.flatten()

group_order = ["Human", "Doubao", "Qwen", "DeepSeek"]
box_colors = ["lightblue", "lightgreen", "lightcoral", "lightsalmon"]

for idx, en_name in enumerate(pos_en_names):
    ax = axes[idx]
    data = [
        df_samples[df_samples["Group"] == g][en_name].values
        for g in group_order
    ]
    bp = ax.boxplot(data, tick_labels=group_order, patch_artist=True)
    for patch, color in zip(bp["boxes"], box_colors):
        patch.set_facecolor(color)
    ax.set_title(f"{en_name} Ratio Distribution")
    ax.set_ylabel("Ratio")
    ax.grid(axis="y", linestyle="--", alpha=0.7)

fig.suptitle(
    "Fig.13  POS Ratio Distribution by Translator Group",
    fontsize=14, y=1.02,
)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig13_pos_ratio_boxplot.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.13 词性比例箱线图 → fig13_pos_ratio_boxplot.png")


print("\n[完成] mannwhitney.py 执行完毕，共生成 1 个 Excel 文件 + 5 张图形。")
