# -*- coding: utf-8 -*-
"""
项目全局配置
================
集中管理路径、随机种子、特征列、中文绘图字体等设置，
其他模块统一从这里导入，避免硬编码分散在各处。
"""
from pathlib import Path

# ---------------- 路径 ----------------
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = ROOT_DIR / "outputs"
FIG_DIR = OUTPUT_DIR / "figures"
MODEL_DIR = OUTPUT_DIR / "models"

for _d in (DATA_DIR, OUTPUT_DIR, FIG_DIR, MODEL_DIR):
    _d.mkdir(parents=True, exist_ok=True)

DATA_FILE = DATA_DIR / "anemia.csv"

# ---------------- 数据 ----------------
TARGET_COL = "Result"                      # 标签：1=贫血，0=正常
FEATURE_COLS = ["Gender", "Hemoglobin", "MCH", "MCHC", "MCV"]

FEATURE_CN = {                             # 字段中文名，用于图表和报告
    "Gender": "性别",
    "Hemoglobin": "血红蛋白(g/dL)",
    "MCH": "平均红细胞血红蛋白量(pg)",
    "MCHC": "平均红细胞血红蛋白浓度(g/dL)",
    "MCV": "平均红细胞体积(fL)",
    "Result": "贫血结果",
}

RANDOM_STATE = 42
TEST_SIZE = 0.2
CV_FOLDS = 5


# ---------------- 绘图 ----------------
def setup_matplotlib():
    """设置 matplotlib 中文显示与统一样式。"""
    import matplotlib
    matplotlib.use("Agg")                  # 无界面后端，便于脚本化出图
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 120
    plt.rcParams["savefig.dpi"] = 300
    plt.rcParams["savefig.bbox"] = "tight"
    plt.rcParams["axes.grid"] = True
    plt.rcParams["grid.alpha"] = 0.3
    return plt
