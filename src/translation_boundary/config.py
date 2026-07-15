"""
config.py —— 全局配置模块

本模块集中管理整个翻译对比分析流水线所需的路径、常量定义、
译员标签映射、翻译技巧分类体系以及词性标注相关集合。

所有路径均相对于项目根目录计算，确保脚本可从任意工作目录
通过安装后的包调用。

参考文献
---------
熊兵. (2014). 翻译研究中的概念混淆——以"翻译策略"、"翻译方法"
    和"翻译技巧"为例. 中国翻译, (3), 82–88.
    —— 本文所采用的翻译技巧分类体系（转换、增译、合译、分译、减译）
      即源自该文献。
"""

from pathlib import Path

# ======================================================================
# 目录路径定义
# ======================================================================

# 项目根目录：自动定位到本文件所在位置的上级目录的上级目录
# 即 translation_boundary 包所在 src/ 的父目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# 原始数据与中间结果存放目录
DATA_DIR = PROJECT_ROOT / "Data"

# 输出图形存放目录（所有图片均采用英文标签）
FIGURE_DIR = PROJECT_ROOT / "Figures_en"


# ======================================================================
# 输入数据文件
# ======================================================================

# 原始翻译技巧标注数据（包含人工标注的技巧与错误信息）
SKILLS_FILE = DATA_DIR / "TranslationSkill.xlsx"

# 对齐后的翻译文本（用于 BERTScore 计算）
ALIGNED_FILE = DATA_DIR / "TranslationSkill_aligned.xlsx"

# 预计算或实时计算的 BERTScore 结果文件
BERTSCORE_INPUT_FILE = DATA_DIR / "Translation_with_BERTScore.xlsx"


# ======================================================================
# 输出数据文件
# ======================================================================

# 翻译技巧分析汇总表
SKILLS_OUTPUT = DATA_DIR / "translation_skills_analysis.xlsx"

# 曼-惠特尼 U 检验与效应量结果
EFFECT_SIZE_OUTPUT = DATA_DIR / "effect_size_results.xlsx"

# BERTScore 计算结果
BERTSCORE_OUTPUT = DATA_DIR / "Translation_with_BERTScore.xlsx"


# ======================================================================
# Excel 工作表名称
# ======================================================================

SKILLS_SHEET = "DataSheet"          # 翻译技巧标注数据所在工作表
ALIGNED_SHEET = "Sheet1"            # 对齐语料所在工作表


# ======================================================================
# 译员（Translator）标签定义
# ======================================================================

# 全部 12 个译员/模型版本（3 位人类 + 3 个 AI 模型 × 3 种提示词条件）
TRANSLATORS: list[str] = [
    "Human_A", "Human_B", "Human_C",                 # 人类译者
    "Doubao_A", "Doubao_B", "Doubao_C",              # 豆包（Doubao）
    "Qwen_A", "Qwen_B", "Qwen_C",                    # 通义千问（Qwen）
    "DeepSeek_A", "DeepSeek_B", "DeepSeek_C",        # DeepSeek
]

# 译员分组：按"模型/人类"归为 4 个组
TRANSLATOR_GROUPS: dict[str, list[str]] = {
    "Human":    ["Human_A", "Human_B", "Human_C"],
    "Doubao":   ["Doubao_A", "Doubao_B", "Doubao_C"],
    "Qwen":     ["Qwen_A", "Qwen_B", "Qwen_C"],
    "DeepSeek": ["DeepSeek_A", "DeepSeek_B", "DeepSeek_C"],
}


# ======================================================================
# 翻译技巧标注列偏移（对应 TranslationSkill.xlsx 的 DataSheet）
# ======================================================================
#
# Excel 列布局（0-based 索引）：
#   [0] = 语句编号    [1] = 原文文本    [2] = 标准译本
#   [3] = 人类A译本   [4] = 技巧        [5] = 错误
#   [6] = 人类B译本   [7] = 技巧        [8] = 错误    ……
# 每位译员占据 3 列：译本 | 技巧 | 错误

# 技巧列的起始偏移量（0-based）
SKILL_COL_START = 4

# 错误列的起始偏移量（0-based）
ERROR_COL_START = 5

# 每位译员占据的列数
COL_SPAN = 3


# ======================================================================
# 翻译技巧分类体系（熊兵, 2014）
# ======================================================================

# 中文技巧名称 → 英文名称映射
SKILL_CN_TO_EN: dict[str, str] = {
    "转换": "Conversion",      # 词类/句式转换
    "增译": "Addition",        # 增词翻译
    "合译": "Combination",     # 合句翻译
    "分译": "Division",        # 分句翻译
    "减译": "Omission",        # 减词翻译
}

# 英文技巧名称列表（保持有序，用于图形和表格）
SKILL_TYPES: list[str] = list(SKILL_CN_TO_EN.values())

# 全部中文技巧名称集合（用于标注匹配）
ALL_SKILL_CN: set[str] = set(SKILL_CN_TO_EN.keys())


# ======================================================================
# 词性标注相关定义（基于 jieba 词性标签体系）
# ======================================================================

# 研究关注的特定词性标签（连词、代词、语气词等）
TARGET_POS: dict[str, str] = {
    "ul": "Coordinative Conjunction",    # 并列连词（如"和"、"与"）
    "c":  "Conjunction",                 # 连词（如"因为"、"虽然"）
    "uj": "Modal Particle",              # 语气助词（如"的"、"了"）
    "r":  "Pronoun",                     # 代词（如"他"、"这"）
}

# 实词（Content Word）词性标签集合
# 包括名词(n)、动词(v)、形容词(a)、副词(d)等
CONTENT_POS: set[str] = {
    "n", "v", "a", "d", "m", "q", "t", "f",
    "ad", "an", "vn",
}

# 虚词（Function Word）词性标签集合
# 包括介词(p)、连词(c)、助词(u)、代词(r)等
FUNCTION_POS: set[str] = {
    "p", "c", "u", "r", "uj", "ul", "eng",
}


# ======================================================================
# BERTScore 相关列名定义
# ======================================================================

# 各译员译本在 Excel 中的中文列名（按 TRANSLATORS 顺序对应）
CANDIDATE_COLS_ALIGNED: list[str] = [
    "人类A译本", "人类B译本", "人类C译本",
    "豆包A译本", "豆包B译本", "豆包C译本",
    "千问A译本", "千问B译本", "千问C译本",
    "DeepseekA译本", "DeepseekB译本", "DeepseekC译本",
]

# 标准参考译本的列名
REFERENCE_COL: str = "标准译本"
