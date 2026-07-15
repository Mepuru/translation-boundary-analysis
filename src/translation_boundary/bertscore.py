"""
bertscore.py —— BERTScore 语义相似度计算模块

功能说明
--------
本模块利用预训练 BERT 模型（bert-base-chinese）计算各 AI/人类译员
翻译文本与标准参考译文之间的语义相似度（BERTScore F1 值）。

BERTScore（Zhang et al., 2020）是一种基于 BERT 上下文嵌入的
自动评估指标，通过计算候选译文与参考译文中词向量的余弦相似度
来评估翻译质量，比传统的 n-gram 指标（如 BLEU）更能捕捉语义等价。

流程说明
--------
1. 读取对齐后的双语句对数据（TranslationSkill_aligned.xlsx）。
2. 逐译员调用 bert-score 库计算所有语句的 BERTScore（P / R / F1）。
3. 若模型下载或计算失败（如无网络环境），自动回退到读取本地
   预存的计算结果。

参考文献
---------
Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., & Artzi, Y. (2020).
    BERTScore: Evaluating Text Generation with BERT. ICLR 2020.
    https://github.com/Tiiiger/bert_score
"""

import pandas as pd
import sys

from .config import DATA_DIR, ALIGNED_FILE, BERTSCORE_OUTPUT


# ======================================================================
# 1. 数据加载（Data Loading）
# ======================================================================

df = pd.read_excel(ALIGNED_FILE, sheet_name="Sheet1")
print(f"[数据加载] 已读取 {len(df)} 条对齐语句对")

# 参考译文列名
reference_col = "标准译本"

# 候选译文列名（12 位译员，按人类→豆包→千问→DeepSeek 顺序）
candidate_cols: list[str] = [
    "人类A译本", "人类B译本", "人类C译本",
    "豆包A译本", "豆包B译本", "豆包C译本",
    "千问A译本", "千问B译本", "千问C译本",
    "DeepseekA译本", "DeepseekB译本", "DeepseekC译本",
]

# 去除参考译文为空的行
df = df.dropna(subset=[reference_col])
refs: list[str] = df[reference_col].tolist()
print(f"[参考译文] 共 {len(refs)} 条参考译文（已去除空值）")


# ======================================================================
# 2. BERTScore 计算与回退（Compute with Fallback）
# ======================================================================

try:
    # 尝试在线加载 bert-score 模型并进行计算
    from bert_score import score

    for col in candidate_cols:
        cands: list[str] = df[col].fillna("").tolist()
        print(f"  [计算中] {col} ...")
        # P: precision, R: recall, F1: 调和平均数
        P, R, F1 = score(
            cands, refs,
            lang="zh",
            model_type="bert-base-chinese",
            verbose=False,
        )
        score_col = f"{col}_BERTScore"
        df[score_col] = F1.tolist()
        print(f"    → 平均 F1 = {F1.mean().item():.4f}")

    # 保存计算结果
    df.to_excel(BERTSCORE_OUTPUT, index=False)
    print(f"\n[计算完成] BERTScore 已保存至：{BERTSCORE_OUTPUT}")

except Exception as e:
    # 若计算失败（如网络问题无法下载模型），读取预存结果
    print(f"[回退] BERTScore 在线计算失败（{e.__class__.__name__}: {e}）")
    print(f"  回退至预存文件：{BERTSCORE_OUTPUT} ...")
    if BERTSCORE_OUTPUT.exists():
        df_cached = pd.read_excel(BERTSCORE_OUTPUT)
        print(f"  已加载 {len(df_cached)} 行预存数据。")
    else:
        print("  [错误] 未找到预存文件，BERTScore 步骤将被跳过。")
        sys.exit(0)


# ======================================================================
# 3. 汇总输出（Summary Statistics）
# ======================================================================

# 定位 BERTScore 列
score_cols: list[str] = [c for c in df.columns if c.endswith("_BERTScore")]
if not score_cols:
    # 若使用回退数据，df 可能未包含新计算列
    score_cols = [c for c in df_cached.columns if c.endswith("_BERTScore")]
    df = df_cached

print("\n── BERTScore 汇总（平均 F1）──")
summary_rows: list[dict[str, str | float]] = []
for col in candidate_cols:
    sc = f"{col}_BERTScore"
    if sc in score_cols:
        m = float(df[sc].mean())
        summary_rows.append({"Translator": col, "Mean_F1": round(m, 4)})
        print(f"  {col:20s}: {m:.4f}")

print("\n[完成] bertscore.py 执行完毕。")
