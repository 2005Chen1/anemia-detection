# -*- coding: utf-8 -*-
"""
数据预处理模块
================
负责：读取原始数据 → 数据质量检查 → 清洗 → 划分训练集/测试集。
所有后续模块都通过本模块拿到干净的数据，保证处理口径一致。
"""
import pandas as pd
from sklearn.model_selection import train_test_split

from config import DATA_FILE, FEATURE_COLS, TARGET_COL, RANDOM_STATE, TEST_SIZE


def load_raw() -> pd.DataFrame:
    """读取原始 CSV。"""
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"未找到数据文件：{DATA_FILE}")
    return pd.read_csv(DATA_FILE)


def quality_report(df: pd.DataFrame) -> dict:
    """数据质量体检：缺失值、重复行、异常值、类别分布。"""
    report = {
        "样本数": len(df),
        "特征数": df.shape[1] - 1,
        "缺失值总数": int(df.isna().sum().sum()),
        "重复行数": int(df.duplicated().sum()),
        "贫血(1)样本": int((df[TARGET_COL] == 1).sum()),
        "正常(0)样本": int((df[TARGET_COL] == 0).sum()),
    }
    report["贫血占比"] = round(report["贫血(1)样本"] / report["样本数"], 4)

    # IQR 法则统计异常值个数（只做统计，不做删除，医学指标中的极端值往往本身有诊断意义）
    outlier_counts = {}
    for col in FEATURE_COLS:
        q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outlier_counts[col] = int(((df[col] < low) | (df[col] > high)).sum())
    report["各特征异常值个数(IQR)"] = outlier_counts
    return report


def clean_data(df: pd.DataFrame, drop_duplicates: bool = True) -> pd.DataFrame:
    """
    清洗规则：
    1. 统一列名、去掉首尾空格；
    2. 重复行处理：默认去重。本数据集无患者 ID，1421 行里有 887 行与其它行
       完全重复，若保留，同一条记录会同时落入训练集和测试集，造成信息泄漏、
       指标虚高（实测保持重复时随机森林测试集准确率 1.0000）。因此默认去重，
       去重后 534 条；把 drop_duplicates 设为 False 可复现"未去重"的对照结果。
    3. 数值列强制转成数值型，非法值置 NaN 后按中位数填补；
    4. Gender 统一为 0/1 整数（0=女，1=男）。
    """
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]

    if drop_duplicates:
        df = df.drop_duplicates().reset_index(drop=True)

    for col in FEATURE_COLS + [TARGET_COL]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 用中位数填补缺失（血液指标分布偏态时中位数比均值稳健）
    for col in FEATURE_COLS:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].median())

    # 标签缺失的行无法用于监督学习，直接丢弃
    df = df.dropna(subset=[TARGET_COL]).reset_index(drop=True)

    df["Gender"] = df["Gender"].round().astype(int).clip(0, 1)
    df[TARGET_COL] = df[TARGET_COL].round().astype(int)
    return df


def split_data(df: pd.DataFrame):
    """按 8:2 分层划分训练集与测试集，保证两边正负样本比例一致。"""
    X = df[FEATURE_COLS]
    y = df[TARGET_COL]
    return train_test_split(
        X, y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,          # 分层抽样，避免小样本下类别比例失真
    )


def get_clean_data():
    """一步到位：读取 + 清洗 + 划分。"""
    df = clean_data(load_raw())
    return df, *split_data(df)


if __name__ == "__main__":
    raw = load_raw()
    print("=== 原始数据 ===")
    for k, v in quality_report(raw).items():
        print(f"{k}: {v}")

    clean = clean_data(raw)
    print(f"\n清洗后：{clean.shape[0]} 行 x {clean.shape[1]} 列")
    print(clean.head().to_string())
