# 翻译边界探索：人类与 AI 翻译文本的多维度对比分析

## 项目概述

本项目对"人类译者与 AI 译者（豆包、通义千问、DeepSeek）在不同提示词条件下生成的翻译文本"进行系统性的多维度对比分析，旨在探索 AI 翻译在翻译技巧运用、词性分布、语义相似度等方面与人类翻译的异同。

### 研究问题

1. **翻译技巧层面**：人类与 AI 译者在翻译技巧（转换、增译、合译、分译、减译）的选择上是否存在系统性差异？
2. **词性分布层面**：人类与 AI 译者在实词/虚词使用比例上是否存在显著差异？
3. **统计推断层面**：特定词性（连词、代词、语气词等）的使用比例差异是否具有统计显著性？
4. **语义相似度层面**：AI 译文的语义质量（以 BERTScore F1 衡量）是否达到或超越人类水平？

## 项目结构

```
├── src/
│   └── translation_boundary/   # Python 分析包
│       ├── __init__.py          # 包初始化
│       ├── config.py            # 全局配置（路径、常量、分类体系）
│       ├── skills_analysis.py   # 模块1：翻译技巧标注分析（Fig.01–Fig.04）
│       ├── pos_analysis.py      # 模块2：词性分布分析（Fig.05–Fig.08）
│       ├── mannwhitney.py       # 模块3：Mann-Whitney U 检验与效应量（Fig.09–Fig.13）
│       ├── bertscore.py         # 模块4：BERTScore 语义相似度计算
│       └── bertscore_figures.py # 模块5：BERTScore 可视化（Fig.14–Fig.15）
├── run_all.py                   # 全流程执行入口
├── pyproject.toml               # 项目元数据与依赖管理（uv）
├── Data/                        # 分析数据（Excel）
│   ├── TranslationSkill.xlsx                 # 原始标注数据
│   ├── TranslationSkill_aligned.xlsx         # 对齐语料
│   ├── Translation_with_BERTScore.xlsx       # BERTScore 计算结果
│   ├── translation_skills_analysis.xlsx      # 技巧分析汇总
│   └── effect_size_results.xlsx              # 统计检验结果
├── Figures_en/                  # 输出图形（英文标签，共15张）
│   ├── fig01_skills_pie.png     ~ fig15_bertscore_boxplot.png
├── Paper/                       # 研究报告
└── Prompt/                      # 提示词定义
```

## 环境要求

- Python ≥ 3.11
- 推荐使用 [uv](https://docs.astral.sh/uv/) 进行包管理

## 快速开始

### 1. 安装 uv（如尚未安装）

```bash
# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 同步依赖

```bash
uv sync
```

### 3. 执行全部分析

```bash
uv run python run_all.py
```

各模块也可独立执行：

```bash
uv run python -m translation_boundary.skills_analysis
uv run python -m translation_boundary.pos_analysis
uv run python -m translation_boundary.mannwhitney
uv run python -m translation_boundary.bertscore
uv run python -m translation_boundary.bertscore_figures
```

## 分析流程

| 模块 | 功能 | 输出 |
|------|------|------|
| skills_analysis | 翻译技巧频次统计与错误分析 | 1 个 Excel + 4 张图形（Fig.01–04） |
| pos_analysis | 基于 jieba 的词性分布分析 | 4 张图形（Fig.05–08） |
| mannwhitney | Mann-Whitney U 检验 + Cliff's delta | 1 个 Excel + 5 张图形（Fig.09–13） |
| bertscore | BERTScore 语义相似度计算 | 1 个 Excel |
| bertscore_figures | BERTScore 可视化与统计摘要 | 2 张图形（Fig.14–15） |

## 参考文献

- 熊兵. (2014). 翻译研究中的概念混淆——以"翻译策略"、"翻译方法"和"翻译技巧"为例. *中国翻译*, (3), 82–88.
- Zhang, T., Kishore, V., Wu, F., Weinberger, K. Q., & Artzi, Y. (2020). BERTScore: Evaluating Text Generation with BERT. *ICLR 2020*.
- Cliff, N. (1993). Dominance statistics: Ordinal analyses to answer ordinal questions. *Psychological Bulletin*, 114(3), 494–509.
- Romano, J., Kromrey, J. D., Coraggio, J., & Skowronek, J. (2006). Appropriate statistics for ordinal level data. *In CARME 2006*.

## 许可

本项目采用 MIT 许可证。
