# -*- coding: utf-8 -*-
"""
项目入口
==========
一键跑完整流程：数据检查 → 探索性分析 → 模型训练 → 测试集评估。

用法：
    python main.py
"""
import sys
from pathlib import Path

# 让脚本在 PyCharm 里直接运行时也能 import 到 src 目录下的模块
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import json

from data_prep import get_clean_data, load_raw, quality_report
from eda import run_eda
from evaluate import evaluate_all
from rule_discovery import run_analysis
from train import train_all
from config import OUTPUT_DIR


def banner(title: str):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def main():
    banner("一、数据质量检查")
    report = quality_report(load_raw())
    for k, v in report.items():
        print(f"  {k}: {v}")

    banner("二、探索性数据分析")
    run_eda()

    banner("三、模型训练与调参")
    model, cv_df, meta = train_all()
    print("\n  交叉验证排名：")
    print(cv_df[["模型", "roc_auc_均值", "f1_均值", "accuracy_均值"]]
          .to_string(index=False))

    banner("四、测试集评估")
    result = evaluate_all()

    banner("五、规则发现与特征消融")
    analysis = run_analysis()

    banner("六、汇总")
    summary = {
        "数据": report,
        "最优模型": meta["best_model"],
        "最优参数": meta["best_params"],
        "交叉验证AUC": round(meta["cv_roc_auc"], 4),
        "测试集": result["metrics@0.5"],
        "最优F1阈值": result["f1_optimal_threshold"],
        "筛查推荐阈值": result["screening_threshold"],
        "规则发现": analysis["rule_discovery"],
        "消融实验": analysis["ablation"],
    }
    (OUTPUT_DIR / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\n全部结果已保存到：{OUTPUT_DIR}")


if __name__ == "__main__":
    main()
