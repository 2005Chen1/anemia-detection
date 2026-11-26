# -*- coding: utf-8 -*-
"""
单样本预测脚本
================
用途：输入一位受检者的血液指标，输出贫血风险概率与判定结果。
支持两种用法：
    1. 交互式：python src/predict.py
    2. 命令行：python src/predict.py --gender 1 --hb 11.2 --mch 20.1 --mchc 30.2 --mcv 78
"""
import argparse
import json

import joblib
import numpy as np
import pandas as pd

from config import FEATURE_COLS, MODEL_DIR, OUTPUT_DIR

# 医学参考范围（成人），仅用于给出解释性提示。
# 血红蛋白的下限按性别分开：本项目第四章的规则发现已经证明，这份数据的判别阈值
# 本身就是分性别的（男 13.4、女 11.95），这里若用同一个下界，会出现"模型判贫血、
# 提示却说正常"的自相矛盾。
# 格式：(男性下限, 女性下限, 上限, 单位)
REFERENCE = {
    "Hemoglobin": (13.0, 12.0, 16.0, "g/dL"),
    "MCH": (27.0, 27.0, 34.0, "pg"),
    "MCHC": (32.0, 32.0, 36.0, "g/dL"),
    "MCV": (80.0, 80.0, 100.0, "fL"),
}


def load_model():
    path = MODEL_DIR / "best_model.joblib"
    if not path.exists():
        raise FileNotFoundError("模型还没训练，请先运行 main.py 或 src/train.py")
    return joblib.load(path)


def explain(values: dict) -> list:
    """对照参考区间，指出偏低/偏高的指标，让结果可解释。"""
    notes = []
    is_male = int(values["Gender"]) == 1
    for col, (low_m, low_f, high, unit) in REFERENCE.items():
        low = low_m if is_male else low_f
        v = values[col]
        if v < low:
            notes.append(f"{col}={v} 低于{'男' if is_male else '女'}性参考下限 {low}{unit}")
        elif v > high:
            notes.append(f"{col}={v} 高于参考上限 {high}{unit}")
    return notes


def predict_one(gender: int, hb: float, mch: float, mchc: float, mcv: float,
                threshold: float = 0.5) -> dict:
    model = load_model()
    values = {"Gender": gender, "Hemoglobin": hb, "MCH": mch, "MCHC": mchc, "MCV": mcv}
    X = pd.DataFrame([values])[FEATURE_COLS]

    prob = float(model.predict_proba(X)[0, 1])
    label = "贫血" if prob >= threshold else "正常"
    result = {
        "输入": values,
        "贫血概率": round(prob, 4),
        "判定阈值": threshold,
        "预测结果": label,
        "指标提示": explain(values),
    }
    return result


def main():
    parser = argparse.ArgumentParser(description="贫血风险单样本预测")
    parser.add_argument("--gender", type=int, help="性别 1=男 0=女")
    parser.add_argument("--hb", type=float, help="血红蛋白")
    parser.add_argument("--mch", type=float, help="MCH")
    parser.add_argument("--mchc", type=float, help="MCHC")
    parser.add_argument("--mcv", type=float, help="MCV")
    parser.add_argument("--threshold", type=float, default=0.5, help="判定阈值，默认 0.5")
    args = parser.parse_args()

    if None in (args.gender, args.hb, args.mch, args.mchc, args.mcv):
        print("=== 交互式输入（直接回车使用括号内默认值） ===")
        g = input("性别 1=男/0=女 (1): ").strip() or "1"
        hb = input("血红蛋白 g/dL (13.5): ").strip() or "13.5"
        mch = input("MCH pg (22.5): ").strip() or "22.5"
        mchc = input("MCHC g/dL (30.5): ").strip() or "30.5"
        mcv = input("MCV fL (85): ").strip() or "85"
        res = predict_one(int(g), float(hb), float(mch), float(mchc), float(mcv),
                          args.threshold)
    else:
        res = predict_one(args.gender, args.hb, args.mch, args.mchc, args.mcv,
                          args.threshold)

    print(json.dumps(res, ensure_ascii=False, indent=2))
    if res["指标提示"]:
        print("\n注意：")
        for n in res["指标提示"]:
            print("  -", n)


if __name__ == "__main__":
    main()
