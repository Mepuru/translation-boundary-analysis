#!/usr/bin/env python3
"""
run_all.py —— 翻译对比分析全流水线执行脚本

功能说明
--------
本脚本按顺序执行翻译对比分析的全部五个模块，生成所有分析结果
（Excel 数据表与 PNG 图形）。

执行顺序
--------
1. skills_analysis    — 翻译技巧标注分析（Fig.01–Fig.04）
2. pos_analysis       — 词性分布分析（Fig.05–Fig.08）
3. mannwhitney        — 曼-惠特尼 U 检验与效应量（Fig.09–Fig.13）
4. bertscore          — BERTScore 语义相似度计算
5. bertscore_figures  — BERTScore 可视化（Fig.14–Fig.15）

使用方法
--------
    uv sync          # 首次使用前安装依赖
    uv run python run_all.py

依赖
-----
请确保已安装所有依赖（pyproject.toml 中声明），
可通过以下命令安装：
    uv sync
"""

import sys
from pathlib import Path


# 将 src/ 目录加入模块搜索路径，确保包可被导入
_src_dir = Path(__file__).resolve().parent / "src"
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))


# ======================================================================
# 模块执行顺序定义
# （每个元素为 (module_name, import_path, description) 三元组）
# ======================================================================

MODULES: list[tuple[str, str, str]] = [
    (
        "translation_boundary.skills_analysis",
        "translation_boundary.skills_analysis",
        "翻译技巧标注分析（Fig.01–Fig.04）",
    ),
    (
        "translation_boundary.pos_analysis",
        "translation_boundary.pos_analysis",
        "词性分布分析——基于 jieba（Fig.05–Fig.08）",
    ),
    (
        "translation_boundary.mannwhitney",
        "translation_boundary.mannwhitney",
        "Mann-Whitney U 检验与效应量（Fig.09–Fig.13）",
    ),
    (
        "translation_boundary.bertscore",
        "translation_boundary.bertscore",
        "BERTScore 语义相似度计算",
    ),
    (
        "translation_boundary.bertscore_figures",
        "translation_boundary.bertscore_figures",
        "BERTScore 可视化（Fig.14–Fig.15）",
    ),
]


# ======================================================================
# 主流程
# ======================================================================

def main() -> int:
    """执行全部分析模块。

    按顺序导入并执行每个模块代码。各模块独立运行：
    若某模块引发异常，流水线捕获错误后继续执行后续模块。

    返回
    -------
    int
        退出码（0 = 全部成功，1 = 存在失败模块）。
    """
    print("=" * 60)
    print("  人类与 AI 翻译对比分析流水线")
    print("  Translation Analysis Pipeline")
    print("=" * 60)

    has_failure = False

    for module_name, import_path, description in MODULES:
        print(f"\n{'─' * 50}")
        print(f"  [{module_name}]  {description}")
        print(f"{'─' * 50}")

        try:
            # 动态导入并执行模块
            import importlib
            mod = importlib.import_module(import_path)
            # 若模块定义了 main() 函数则调用之，否则直接执行（顶级代码）
            if hasattr(mod, "main") and callable(mod.main):
                mod.main()
            print(f"  ✓ {module_name} 执行成功")
        except Exception as exc:
            print(f"  ✗ {module_name} 执行失败：{exc}")
            has_failure = True

    # 定位输出目录
    project_root = Path(__file__).resolve().parent
    figures_dir = project_root / "Figures_en"
    data_dir = project_root / "Data"

    print(f"\n{'=' * 60}")
    print("  流水线执行完毕")
    print(f"{'=' * 60}")
    print(f"\n输出文件位置：")
    print(f"  - 数据表格：{data_dir}/")
    print(f"  - 可视化图形：{figures_dir}/")

    return 1 if has_failure else 0


if __name__ == "__main__":
    sys.exit(main())
