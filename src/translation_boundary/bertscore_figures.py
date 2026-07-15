"""
bertscore_figures.py —— BERTScore 可视化模块

功能说明
--------
本模块读取 BERTScore 计算结果（Translation_with_BERTScore.xlsx），
对语义相似度得分进行可视化和统计分析，从语义层面比较
人类译者和 AI 译者的翻译质量差异。

输出图形（全部采用英文标签，保存至 Figures_en/）
  - Fig.14   BERTScore 热力图（逐句 × 逐译员）
  - Fig.15   BERTScore 分布箱线图（按译员）

同时输出整体统计量和分组统计量（均值、标准差、中位数）。

参考文献
---------
Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., & Artzi, Y. (2020).
    BERTScore: Evaluating Text Generation with BERT. ICLR 2020.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

from .config import DATA_DIR, FIGURE_DIR, BERTSCORE_INPUT_FILE, TRANSLATOR_GROUPS


# ======================================================================
# 1. 数据加载（Data Loading）
# ======================================================================

df = pd.read_excel(BERTSCORE_INPUT_FILE)
print(f"[数据加载] 已读取 {len(df)} 行 BERTScore 数据")

# 识别所有 BERTScore 列
score_cols: list[str] = sorted(
    [c for c in df.columns if c.endswith("_BERTScore")]
)
print(f"[BERTScore 列] 共发现 {len(score_cols)} 列")

# 中文列名 → 英文显示标签的映射
CN_TO_EN_LABEL: dict[str, str] = {
    "人类A译本": "Human_A",
    "人类B译本": "Human_B",
    "人类C译本": "Human_C",
    "豆包A译本": "Doubao_A",
    "豆包B译本": "Doubao_B",
    "豆包C译本": "Doubao_C",
    "千问A译本": "Qwen_A",
    "千问B译本": "Qwen_B",
    "千问C译本": "Qwen_C",
    "DeepseekA译本": "DeepSeek_A",
    "DeepseekB译本": "DeepSeek_B",
    "DeepseekC译本": "DeepSeek_C",
}

LABEL_MAP: dict[str, str] = {}
for sc in score_cols:
    for cn, en in CN_TO_EN_LABEL.items():
        if sc.startswith(cn):
            LABEL_MAP[sc] = en
            break
    if sc not in LABEL_MAP:
        LABEL_MAP[sc] = sc.replace("_BERTScore", "")

# 确保数值类型正确
for col in score_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")


# ======================================================================
# 2. 总体统计量（Overall Statistics）
# ======================================================================

stats = df[score_cols].describe().T[["mean", "std"]].round(4)
stats.columns = ["Mean_F1", "Std"]
stats["Median"] = df[score_cols].median().round(4)
stats["Translator"] = [LABEL_MAP.get(c, c.replace("_BERTScore", "")) for c in stats.index]
stats = stats.sort_values("Mean_F1", ascending=False)

print("\n── 整体统计量（按平均 F1 降序）──")
print(stats[["Translator", "Mean_F1", "Std", "Median"]].to_string(index=False))


# ======================================================================
# 3. 分组统计量（Group Statistics: Human / Doubao / Qwen / DeepSeek）
# ======================================================================

# 英文标签 → 中文列名的中间映射
CN_MAP_REVERSE: dict[str, str] = {
    "Human_A": "人类A译本", "Human_B": "人类B译本", "Human_C": "人类C译本",
    "Doubao_A": "豆包A译本", "Doubao_B": "豆包B译本", "Doubao_C": "豆包C译本",
    "Qwen_A": "千问A译本", "Qwen_B": "千问B译本", "Qwen_C": "千问C译本",
    "DeepSeek_A": "DeepseekA译本", "DeepSeek_B": "DeepseekB译本", "DeepSeek_C": "DeepseekC译本",
}

group_map: dict[str, dict[str, float]] = {}
for group_name, members in TRANSLATOR_GROUPS.items():
    matched = [
        f"{CN_MAP_REVERSE[m]}_BERTScore"
        for m in members
        if f"{CN_MAP_REVERSE[m]}_BERTScore" in score_cols
    ]
    if matched:
        group_data = df[matched].mean(axis=1).dropna()
        group_map[group_name] = {
            "Mean": float(group_data.mean()),
            "Std": float(group_data.std()),
            "Median": float(group_data.median()),
        }

print("\n── 分组统计量 ──")
for g, s in sorted(group_map.items(), key=lambda x: -x[1]["Mean"]):
    print(f"  {g:10s}: Mean={s['Mean']:.4f}, SD={s['Std']:.4f}, Median={s['Median']:.4f}")


# ======================================================================
# 4. 可视化图形生成（Figures, English Labels）
# ======================================================================

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

# 准备热力图数据
heatmap_data = df[score_cols].copy()
heatmap_data.columns = [LABEL_MAP[c] for c in heatmap_data.columns]


# ------------------------------------------------------------------
# Fig.14 —— BERTScore 热力图（逐句 × 逐译员）
# 颜色深浅反映每条语句在各译员版本上的语义相似度
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(14, max(6, len(heatmap_data) * 0.4 + 2)))
sns.heatmap(
    heatmap_data,
    annot=True,
    fmt=".3f",
    cmap="YlGnBu",
    cbar_kws={"label": "BERTScore (F1)"},
    linewidths=0.5,
    ax=ax,
)
ax.set_title("Fig.14  BERTScore (F1) Heatmap Across Sentences", fontsize=13)
ax.set_xlabel("Translator")
ax.set_ylabel("Sentence ID")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig14_bertscore_heatmap.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.14 BERTScore 热力图 → fig14_bertscore_heatmap.png")


# ------------------------------------------------------------------
# Fig.15 —— BERTScore 分布箱线图
# 展示各译员 BERTScore 的分布形态、中位数和离群值
# ------------------------------------------------------------------
df_long = df[score_cols].melt(var_name="Translator", value_name="BERTScore")
df_long["Translator"] = df_long["Translator"].map(LABEL_MAP)

fig, ax = plt.subplots(figsize=(12, 5))
order = sorted(set(LABEL_MAP.values()))
sns.boxplot(
    data=df_long,
    x="Translator",
    y="BERTScore",
    order=order,
    palette="Set2",
    ax=ax,
)
ax.tick_params(axis="x", rotation=45)
ax.set_title("Fig.15  BERTScore Distribution by Translator", fontsize=13)
ax.set_ylabel("BERTScore (F1)")
ax.grid(axis="y", linestyle="--", alpha=0.7)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig15_bertscore_boxplot.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.15 BERTScore 箱线图 → fig15_bertscore_boxplot.png")


# ======================================================================
# 5. 关键发现摘要（Key Takeaways）
# ======================================================================

print("\n── 关键发现摘要 ──")

best_translator = LABEL_MAP.get(
    stats.index[0], stats.index[0].replace("_BERTScore", "")
)
print(f"  ★ 最佳译员：{best_translator}（平均 F1 = {stats.iloc[0]['Mean_F1']:.4f}）")

best_group = max(group_map, key=lambda g: group_map[g]["Mean"])
print(f"  ★ 最佳分组：{best_group}（平均 F1 = {group_map[best_group]['Mean']:.4f}）")

max_score = float(df[score_cols].max().max())
max_loc = df[score_cols].stack().idxmax()
max_col_en = LABEL_MAP.get(max_loc[1], max_loc[1].replace("_BERTScore", ""))
print(f"  ★ 单句最高分：{max_score:.4f}（语句 {max_loc[0]}, {max_col_en}）")

min_score = float(df[score_cols].min().min())
print(f"  ★ 单句最低分：{min_score:.4f}")

print("\n[完成] bertscore_figures.py 执行完毕，共生成 2 张图形。")
