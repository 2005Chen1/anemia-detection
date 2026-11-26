# -*- coding: utf-8 -*-
"""
探索性数据分析（EDA）
======================
回答几个关键问题：
1. 标签是否均衡？
2. 各血液指标在"贫血/正常"两类间的分布差异有多大？
3. 指标之间是否存在强共线性（会影响逻辑回归的可解释性）？
"""
import pandas as pd
import seaborn as sns

from config import FEATURE_COLS, TARGET_COL, FEATURE_CN, FIG_DIR, setup_matplotlib
from data_prep import load_raw, clean_data


def plot_class_balance(df: pd.DataFrame, plt):
    """图 1：类别分布。"""
    counts = df[TARGET_COL].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(5, 4))
    bars = ax.bar(["正常(0)", "贫血(1)"], counts.values, color=["#4C9F70", "#D1495B"])
    for b, v in zip(bars, counts.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 8, f"{v}\n({v/len(df):.1%})",
                ha="center", fontsize=10)
    ax.set_ylabel("样本数")
    ax.set_title("类别分布")
    ax.set_ylim(0, counts.max() * 1.2)
    fig.savefig(FIG_DIR / "fig1_class_balance.png")
    plt.close(fig)


def plot_distributions(df: pd.DataFrame, plt):
    """图 2：各指标按类别拆分的分布直方图。"""
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    axes = axes.ravel()
    for i, col in enumerate(FEATURE_COLS):
        sns.histplot(data=df, x=col, hue=TARGET_COL, kde=True, bins=25,
                     palette=["#4C9F70", "#D1495B"], alpha=0.55, ax=axes[i])
        axes[i].set_title(FEATURE_CN.get(col, col), fontsize=11)
        axes[i].set_xlabel("")
        axes[i].set_ylabel("频数")
    for j in range(len(FEATURE_COLS), len(axes)):
        axes[j].axis("off")
    # 图内不再写“图N …”：编号由报告正文的题注负责，避免同一条标题出现两次
    fig.suptitle("各指标在两类样本中的分布", y=1.02)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_distributions.png")
    plt.close(fig)


def plot_boxplots(df: pd.DataFrame, plt):
    """图 3：箱线图，直观比较两类样本的中位数与离散程度。"""
    fig, axes = plt.subplots(1, 4, figsize=(15, 4))
    for ax, col in zip(axes, ["Hemoglobin", "MCH", "MCHC", "MCV"]):
        sns.boxplot(data=df, x=TARGET_COL, y=col, hue=TARGET_COL, legend=False,
                    palette=["#4C9F70", "#D1495B"], width=0.55, ax=ax)
        ax.set_title(FEATURE_CN.get(col, col), fontsize=11)
        ax.set_xlabel("贫血(1)/正常(0)")
        ax.set_ylabel("")
    fig.suptitle("关键指标分组箱线图", y=1.03)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_boxplots.png")
    plt.close(fig)


def plot_correlation(df: pd.DataFrame, plt):
    """图 4：皮尔逊相关系数热力图。"""
    corr = df[FEATURE_COLS + [TARGET_COL]].corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(6.5, 5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                vmin=-1, vmax=1, square=True, linewidths=0.5, ax=ax,
                cbar_kws={"label": "相关系数"})
    ax.set_title("特征与标签的相关系数矩阵")
    ax.set_xticklabels([FEATURE_CN.get(c, c) for c in corr.columns], rotation=35, ha="right")
    ax.set_yticklabels([FEATURE_CN.get(c, c) for c in corr.index], rotation=0)
    fig.savefig(FIG_DIR / "fig4_correlation.png")
    plt.close(fig)


def statistical_summary(df: pd.DataFrame) -> pd.DataFrame:
    """两类样本各指标的均值/标准差对比表，供报告第三部分使用。"""
    g = df.groupby(TARGET_COL)[FEATURE_COLS].agg(["mean", "std"]).round(2)
    g.to_csv(FIG_DIR.parent / "group_summary.csv", encoding="utf-8-sig")
    return g


def run_eda() -> dict:
    plt = setup_matplotlib()
    df = clean_data(load_raw())

    plot_class_balance(df, plt)
    plot_distributions(df, plt)
    plot_boxplots(df, plt)
    plot_correlation(df, plt)
    summary = statistical_summary(df)

    print("[EDA] 图表已保存至 outputs/figures/")
    print(summary.to_string())
    return {"shape": df.shape, "summary": summary}


if __name__ == "__main__":
    run_eda()
