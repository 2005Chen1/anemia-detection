# -*- coding: utf-8 -*-
"""
模型评估模块
==============
在独立测试集上评估最终模型，并生成报告所需的全部图表：
1. 各指标汇总表；2. 混淆矩阵；3. ROC 曲线；4. PR 曲线；
5. 阈值-召回/精确率权衡曲线；6. 特征重要性。
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score,
                             recall_score, roc_auc_score, roc_curve)

from config import FEATURE_CN, FEATURE_COLS, FIG_DIR, MODEL_DIR, OUTPUT_DIR, setup_matplotlib
from data_prep import get_clean_data


def calc_metrics(y_true, y_pred, y_prob) -> dict:
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return {
        "准确率 Accuracy": round(accuracy_score(y_true, y_pred), 4),
        "精确率 Precision": round(precision_score(y_true, y_pred), 4),
        "召回率 Recall": round(recall_score(y_true, y_pred), 4),
        "F1 值": round(f1_score(y_true, y_pred), 4),
        "ROC-AUC": round(roc_auc_score(y_true, y_prob), 4),
        "特异度 Specificity": round(tn / (tn + fp), 4),
        "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn),
    }


def plot_confusion(y_true, y_pred, plt):
    cm = confusion_matrix(y_true, y_pred)
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(cm, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, cm[i, j], ha="center", va="center",
                    fontsize=16, color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xticks([0, 1], ["预测正常", "预测贫血"])
    ax.set_yticks([0, 1], ["真实正常", "真实贫血"])
    ax.set_title("测试集混淆矩阵")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.savefig(FIG_DIR / "fig5_confusion.png")
    plt.close(fig)


def plot_roc_pr(y_true, y_prob, plt):
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    auc_val = roc_auc_score(y_true, y_prob)
    prec, rec, _ = precision_recall_curve(y_true, y_prob)
    # PR 曲线下的面积用 average_precision_score（阶梯积分）。
    # 早先这里写的是 auc(rec, prec)：recall 是递减的，梯形积分会算出负值或偏小的面积，
    # 只是因为本数据完全可分、面积恒为 1.0 才没有暴露。
    ap = average_precision_score(y_true, y_prob)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].plot(fpr, tpr, color="#D1495B", lw=2, label=f"ROC (AUC={auc_val:.4f})")
    axes[0].plot([0, 1], [0, 1], "--", color="gray", lw=1, label="随机猜测")
    axes[0].set_xlabel("假阳性率 FPR")
    axes[0].set_ylabel("真阳性率 TPR")
    axes[0].set_title("ROC 曲线")
    axes[0].legend(loc="lower right")

    axes[1].plot(rec, prec, color="#4C9F70", lw=2, label=f"PR (AUC={ap:.4f})")
    axes[1].set_xlabel("召回率 Recall")
    axes[1].set_ylabel("精确率 Precision")
    axes[1].set_title("PR 曲线")
    axes[1].legend(loc="lower left")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig6_roc_pr.png")
    plt.close(fig)
    return {"roc_auc": auc_val, "pr_auc": ap}


def plot_threshold_curve(y_true, y_prob, plt):
    """阈值扫描：报告里用来讨论"筛查场景应取哪个阈值"。"""
    thresholds = np.arange(0.05, 0.96, 0.01)
    rows = []
    for t in thresholds:
        y_pred = (y_prob >= t).astype(int)
        rows.append({
            "threshold": t,
            "recall": recall_score(y_true, y_pred),
            "precision": precision_score(y_true, y_pred, zero_division=0),
            "f1": f1_score(y_true, y_pred),
        })
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "threshold_analysis.csv", index=False, encoding="utf-8-sig")

    best_f1 = df.loc[df["f1"].idxmax()]
    # 筛查场景：在精确率不低于 0.85 的前提下，找召回率最高的阈值
    cand = df[df["precision"] >= 0.85]
    best_recall = cand.loc[cand["recall"].idxmax()] if len(cand) else best_f1

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(df["threshold"], df["recall"], label="召回率", color="#D1495B", lw=2)
    ax.plot(df["threshold"], df["precision"], label="精确率", color="#2A6F97", lw=2)
    ax.plot(df["threshold"], df["f1"], label="F1", color="#4C9F70", lw=2)
    ax.axvline(best_f1["threshold"], ls="--", color="gray", lw=1,
               label=f"F1 最优阈值={best_f1['threshold']:.2f}")
    ax.set_xlabel("判定阈值")
    ax.set_ylabel("指标值")
    ax.set_title("阈值与召回率/精确率的权衡")
    ax.legend(fontsize=9)
    fig.savefig(FIG_DIR / "fig7_threshold.png")
    plt.close(fig)

    return {
        "f1_optimal_threshold": round(float(best_f1["threshold"]), 2),
        "f1_optimal_recall": round(float(best_f1["recall"]), 4),
        "screening_threshold": round(float(best_recall["threshold"]), 2),
        "screening_recall": round(float(best_recall["recall"]), 4),
        "screening_precision": round(float(best_recall["precision"]), 4),
    }


def plot_feature_importance(model, plt):
    """树模型看 feature_importances_，线性模型看系数绝对值。"""
    clf = model.named_steps.get("clf", None)
    names = [FEATURE_CN.get(c, c) for c in FEATURE_COLS]

    if hasattr(clf, "feature_importances_"):
        values = clf.feature_importances_
        title, xlabel = "特征重要性（随机森林/梯度提升）", "重要性"
    elif hasattr(clf, "coef_"):
        values = np.abs(clf.coef_[0])
        title, xlabel = "特征重要性（标准化后系数绝对值）", "|系数|"
    else:
        print("[评估] 当前模型不支持特征重要性输出")
        return None

    order = np.argsort(values)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh([names[i] for i in order], values[order], color="#2A6F97")
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    fig.savefig(FIG_DIR / "fig8_feature_importance.png")
    plt.close(fig)

    imp = pd.DataFrame({"feature": list(FEATURE_COLS),
                        "value": values}).sort_values("value", ascending=False)
    imp.to_csv(OUTPUT_DIR / "feature_importance.csv", index=False, encoding="utf-8-sig")
    return imp


def evaluate_all():
    plt = setup_matplotlib()
    model_path = MODEL_DIR / "best_model.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"模型还没训练，请先运行 main.py：{model_path}")
    model = joblib.load(model_path)
    _, _, X_test, _, y_test = get_clean_data()

    y_prob = model.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)

    metrics = calc_metrics(y_test, y_pred, y_prob)
    print("[评估] 测试集指标（阈值 0.5）：")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    plot_confusion(y_test, y_pred, plt)
    pr = plot_roc_pr(y_test, y_prob, plt)
    thr = plot_threshold_curve(y_test, y_prob, plt)
    imp = plot_feature_importance(model, plt)

    result = {"metrics@0.5": metrics, **{k: round(v, 4) for k, v in pr.items()}, **thr}
    if imp is not None:
        result["feature_importance"] = imp.set_index("feature")["value"].round(4).to_dict()

    (OUTPUT_DIR / "evaluation.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame([metrics]).to_csv(OUTPUT_DIR / "test_metrics.csv",
                                   index=False, encoding="utf-8-sig")
    print("[评估] 结果已保存至 outputs/")
    return result


if __name__ == "__main__":
    evaluate_all()
