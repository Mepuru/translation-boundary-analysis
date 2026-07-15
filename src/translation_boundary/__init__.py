"""
translation_boundary — 翻译边界研究分析包

本软件包实现了对"人类译者与 AI 译者（豆包、千问、DeepSeek）
在不同提示词条件下生成的翻译文本"的多维度对比分析流程。

模块功能概览
-------------
config               全局配置（路径、常量、标签映射）
skills_analysis      翻译技巧标注分析（频次统计 & 可视化，Fig.01–Fig.04）
pos_analysis         词性分布分析（jieba 分词 & 可视化，Fig.05–Fig.08）
mannwhitney          曼-惠特尼 U 检验 + 效应量（Cliff's delta，Fig.09–Fig.13）
bertscore            BERTScore 语义相似度计算
bertscore_figures    BERTScore 可视化（Fig.14–Fig.15）
run_all              全流程顺序执行入口

参考文献
---------
熊兵. (2014). 翻译研究中的概念混淆——以"翻译策略"、"翻译方法"和"翻译技巧"为例.
    中国翻译, (3), 82–88.
Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., & Artzi, Y. (2020).
    BERTScore: Evaluating Text Generation with BERT. ICLR 2020.
"""

__version__ = "1.0.0"
