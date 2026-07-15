"""
pos_analysis.py —— 词性分布分析模块

功能说明
--------
本模块利用 jieba 分词工具对翻译文本进行词性标注，从词汇层面
比较人类译者和 AI 译者在实词/虚词使用上的差异。分析维度包括：

  1. 实词占比（Content Word Ratio）—— 反映信息密度
  2. 虚词占比（Function Word Ratio）—— 反映语法复杂度
  3. 实词内部构成（Content Word Internal Composition）
  4. 虚词内部构成（Function Word Internal Composition）

输出图形（全部采用英文标签，保存至 Figures_en/）
  - Fig.05 各译者组实词占比柱状图
  - Fig.06 各译者组虚词占比柱状图
  - Fig.07 实词内部构成堆叠柱状图
  - Fig.08 虚词内部构成堆叠柱状图

词性标签体系说明
-----------------
本模块使用 jieba.posseg 的默认词性标签体系。实词与虚词的分类
参照汉语语法学的通行划分，具体映射定义见 config.py 中的
CONTENT_POS 和 FUNCTION_POS 集合。
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from collections import Counter

import jieba
import jieba.posseg as pseg

from .config import (
    DATA_DIR,
    FIGURE_DIR,
    SKILLS_FILE,
    SKILLS_SHEET,
    TRANSLATORS,
    TRANSLATOR_GROUPS,
    CONTENT_POS,
    FUNCTION_POS,
)


# ======================================================================
# 1. 数据加载（Data Loading）
# ======================================================================

df = pd.read_excel(SKILLS_FILE, sheet_name=SKILLS_SHEET, header=0)
print(f"[数据加载] 已读取 {len(df)} 条语句记录")

# Excel 中文列名 → 英文学术标签的映射
# Excel 列布局：[0]=语句编号, [1]=原文, [2]=标准译本,
#               [3]=人类A译本, [4]=技巧, [5]=错误, [6]=人类B译本 ...
CN_COL_MAP: dict[str, str] = {
    "Human_A":    "人类A译本",
    "Human_B":    "人类B译本",
    "Human_C":    "人类C译本",
    "Doubao_A":   "豆包A译本",
    "Doubao_B":   "豆包B译本",
    "Doubao_C":   "豆包C译本",
    "Qwen_A":     "千问A译本",
    "Qwen_B":     "千问B译本",
    "Qwen_C":     "千问C译本",
    "DeepSeek_A": "DeepseekA译本",
    "DeepSeek_B": "DeepseekB译本",
    "DeepSeek_C": "DeepseekC译本",
}

# 构建（文本, 所属组）元组列表，用于后续词性分析
data_pairs: list[tuple[str, str]] = []  # 元素格式：(text, group_name)

for t_name in TRANSLATORS:
    col_cn = CN_COL_MAP[t_name]
    # 确定该译员所属的分组
    group = next(
        g for g, members in TRANSLATOR_GROUPS.items()
        if t_name in members
    )
    for cell in df[col_cn].dropna():
        if isinstance(cell, str) and cell.strip():
            data_pairs.append((cell.strip(), group))

print(f"[数据准备] 共构建 {len(data_pairs)} 条（文本 × 分组）记录")


# ======================================================================
# 2. 词性标注与聚合（POS Tagging & Aggregation）
# ======================================================================

def get_pos_distribution(text: str) -> Counter:
    """对单条文本进行 jieba 词性标注，返回词性标签频次计数器。

    参数
    ----------
    text : str
        待分析的翻译文本。

    返回
    -------
    Counter
        键为 jieba 词性标签（如 "n", "v", "p"），值为该标签出现频次。
        标点符号（"x"、"w"）不纳入计数。
    """
    counter: Counter = Counter()
    for _word, flag in pseg.cut(text):
        if flag in ("x", "w"):  # 排除未知词和标点
            continue
        counter[flag] += 1
    return counter


# 按分组聚合词性频次
pos_by_group: dict[str, Counter] = {g: Counter() for g in TRANSLATOR_GROUPS}
total_words_by_group: dict[str, int] = {g: 0 for g in TRANSLATOR_GROUPS}

for text, group in data_pairs:
    c = get_pos_distribution(text)
    pos_by_group[group] += c
    total_words_by_group[group] += sum(c.values())

print("[词性标注] jieba 词性标注与分组聚合完成")


# ======================================================================
# 3. 实词 / 虚词占比计算
# ======================================================================

content_ratio: dict[str, float] = {}
function_ratio: dict[str, float] = {}

for g in TRANSLATOR_GROUPS:
    total = total_words_by_group[g]
    content_sum = sum(
        pos_by_group[g][p] for p in CONTENT_POS if p in pos_by_group[g]
    )
    function_sum = sum(
        pos_by_group[g][p] for p in FUNCTION_POS if p in pos_by_group[g]
    )
    content_ratio[g] = content_sum / total if total > 0 else 0.0
    function_ratio[g] = function_sum / total if total > 0 else 0.0


# ======================================================================
# 4. 可视化图形生成（Figures, English Labels）
# ======================================================================

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

groups_list = list(TRANSLATOR_GROUPS.keys())


# ------------------------------------------------------------------
# Fig.05 —— 各译者组实词占比柱状图
# 实词（名词、动词、形容词等）承载主要语义信息，
# 其占比可侧面反映翻译文本的信息密度
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 5))
vals_c = [content_ratio[g] for g in groups_list]
ax.bar(groups_list, vals_c, color="skyblue", edgecolor="black")
ax.set_title("Fig.05  Content Word Ratio by Translator Group", fontsize=13)
ax.set_ylabel("Ratio")
ax.set_xlabel("Translator Group")
for i, v in enumerate(vals_c):
    ax.text(i, v + 0.005, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig05_content_word_ratio.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.05 各译者组实词占比 → fig05_content_word_ratio.png")


# ------------------------------------------------------------------
# Fig.06 —— 各译者组虚词占比柱状图
# 虚词（介词、连词、助词等）体现语法结构复杂度
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 5))
vals_f = [function_ratio[g] for g in groups_list]
ax.bar(groups_list, vals_f, color="lightcoral", edgecolor="black")
ax.set_title("Fig.06  Function Word Ratio by Translator Group", fontsize=13)
ax.set_ylabel("Ratio")
ax.set_xlabel("Translator Group")
for i, v in enumerate(vals_f):
    ax.text(i, v + 0.005, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig06_function_word_ratio.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.06 各译者组虚词占比 → fig06_function_word_ratio.png")


# ------------------------------------------------------------------
# 5. 词性内部构成分析（比例相对于各组总词数）
# ------------------------------------------------------------------

# jieba 词性标签 → 英文可读名称映射（用于图形图例）
POS_CN_NAMES: dict[str, str] = {
    # 实词
    "n":  "Noun",       # 名词
    "v":  "Verb",       # 动词
    "a":  "Adj",        # 形容词
    "d":  "Adv",        # 副词
    "m":  "Numeral",    # 数词
    "q":  "Classifier", # 量词
    "t":  "Time",       # 时间词
    "f":  "Location",   # 方位词
    "ad": "Adj-Adv",    # 副形词
    "an": "Adj-Noun",   # 名形词
    "vn": "Verb-Noun",  # 动名词
    # 虚词
    "p":  "Prep",             # 介词
    "c":  "Conj",             # 连词
    "u":  "Particle",         # 助词
    "r":  "Pronoun",          # 代词
    "uj": "Modal Part.",      # 语气助词
    "ul": "Coordinative Conj.", # 并列连词
    "eng": "Onomatopoeia",    # 拟声词/外来词
}


def build_internal_df(
    pos_set: set[str],
    by_group: dict[str, Counter],
    total_by_group: dict[str, int],
    pos_names: dict[str, str],
) -> pd.DataFrame:
    """构建词性内部构成比例 DataFrame。

    对指定的词性标签集合（实词集或虚词集），计算每种词性在各译员组
    中的频次占该组总词数的比例，用于绘制堆叠柱状图。

    参数
    ----------
    pos_set : set[str]
        关注的词性标签集合。
    by_group : dict[str, Counter]
        各译员组的词性频次汇总。
    total_by_group : dict[str, int]
        各译员组的总词数。
    pos_names : dict[str, str]
        词性标签的英文名称映射。

    返回
    -------
    pd.DataFrame
        行为译员组，列为词性名称，值为该词性占比。
        全零列自动去除。
    """
    rows: list[dict[str, str | float]] = []
    for g in groups_list:
        total = total_by_group[g]
        row: dict[str, str | float] = {"Group": g}
        for pos in pos_set:
            name = pos_names.get(pos, pos)
            row[name] = by_group[g].get(pos, 0) / total if total > 0 else 0.0
        rows.append(row)
    df_in = pd.DataFrame(rows).set_index("Group")
    # 去除全零列（该词性在任意组中均未出现）
    df_in = df_in.loc[:, (df_in > 0).any(axis=0)]
    return df_in


# ------------------------------------------------------------------
# Fig.07 —— 实词内部构成堆叠柱状图
# 展示各组在名词、动词、形容词等实词使用上的结构性差异
# ------------------------------------------------------------------
df_ci = build_internal_df(CONTENT_POS, pos_by_group, total_words_by_group, POS_CN_NAMES)
fig, ax = plt.subplots(figsize=(9, 6))
df_ci.plot(kind="bar", stacked=True, ax=ax, colormap="viridis")
ax.set_title(
    "Fig.07  Content Word Internal Composition (ratio to total words)",
    fontsize=13,
)
ax.set_xlabel("Translator Group")
ax.set_ylabel("Ratio")
ax.legend(title="POS", bbox_to_anchor=(1.05, 1), loc="upper left")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig07_content_internal.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.07 实词内部构成 → fig07_content_internal.png")


# ------------------------------------------------------------------
# Fig.08 —— 虚词内部构成堆叠柱状图
# 展示各组在介词、连词、助词等虚词使用上的结构性差异
# ------------------------------------------------------------------
df_fi = build_internal_df(FUNCTION_POS, pos_by_group, total_words_by_group, POS_CN_NAMES)
fig, ax = plt.subplots(figsize=(9, 6))
df_fi.plot(kind="bar", stacked=True, ax=ax, colormap="plasma")
ax.set_title(
    "Fig.08  Function Word Internal Composition (ratio to total words)",
    fontsize=13,
)
ax.set_xlabel("Translator Group")
ax.set_ylabel("Ratio")
ax.legend(title="POS", bbox_to_anchor=(1.05, 1), loc="upper left")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fig08_function_internal.png", dpi=200, bbox_inches="tight")
plt.close()
print("[图形保存] Fig.08 虚词内部构成 → fig08_function_internal.png")


print("\n[完成] pos_analysis.py 执行完毕，共生成 4 张图形。")
