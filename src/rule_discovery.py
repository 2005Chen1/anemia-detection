# -*- coding: utf-8 -*-
"""
规则发现与特征消融实验
========================
本项目使用的公开数据集有一个值得写进报告的特性：
标签并非来自模糊的人工判断，而是**由性别分层的血红蛋白阈值生成**的。
本模块用两件事去验证这一点：

1. 规则发现：训练一棵深度为 2 的决策树，把学到的判别规则翻译成人话；
2. 特征消融：逐个 / 成组去掉特征重新训练，观察性能下降幅度，
   量化"血红蛋白到底有多重要"。
"""
import json

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree

from config import (FEATURE_COLS, FEATURE_CN, FIG_DIR, OUTPUT_DIR, RANDOM_STATE,
                    TEST_SIZE, setup_matplotlib)
from data_prep import get_clean_data


def discover_rules(X_train, y_train, X_test, y_test, plt):
    """训练深度 3 的决策树并导出判别规则。"""
    tree = DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE)
    tree.fit(X_train, y_train)

    rules_text = export_text(tree, feature_names=[FEATURE_CN.get(c, c) for c in FEATURE_COLS])
    acc = accuracy_score(y_test, tree.predict(X_test))
    print(f"[规则发现] 深度 3 决策树测试集准确率：{acc:.4f}")
    print(rules_text)

    fig, ax = plt.subplots(figsize=(11, 5))
    plot_tree(tree, feature_names=[FEATURE_CN.get(c, c) for c in FEATURE_COLS],
              class_names=["正常", "贫血"], filled=True, rounded=True,
              impurity=False, proportion=True, ax=ax)
    ax.set_title("深度 3 决策树：可直接读出临床判据")
    fig.savefig(FIG_DIR / "fig9_decision_tree.png")
    plt.close(fig)

    (OUTPUT_DIR / "discovered_rules.txt").write_text(rules_text, encoding="utf-8")
    return {"tree_accuracy": round(float(acc), 4), "rules": rules_text}


def gender_threshold_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    直接验证"标签是否由性别分层的血红蛋白阈值定义"：
    对每个性别单独扫描血红蛋白阈值，看能否用一个阈值完全分开两类。
    """
    rows = []
    for gval, gname in [(1, "男"), (0, "女")]:
        sub = df[df["Gender"] == gval]
        best_acc, best_t = 0.0, None
        # np.arange 不含终点，这里 +0.05 让血红蛋白最大值的样本也能被扫到
        for t in np.arange(sub["Hemoglobin"].min(),
                           sub["Hemoglobin"].max() + 0.05, 0.05):
            acc = ((sub["Hemoglobin"] < t).astype(int) == sub["Result"]).mean()
            if acc > best_acc:
                best_acc, best_t = acc, round(float(t), 2)
        rows.append({"性别": gname, "样本数": len(sub),
                     "最优Hb阈值": best_t, "该阈值下准确率": round(float(best_acc), 4),
                     "贫血组Hb范围": f"{sub[sub['Result']==1]['Hemoglobin'].min()}~{sub[sub['Result']==1]['Hemoglobin'].max()}",
                     "正常组Hb范围": f"{sub[sub['Result']==0]['Hemoglobin'].min()}~{sub[sub['Result']==0]['Hemoglobin'].max()}"})
    res = pd.DataFrame(rows)
    res.to_csv(OUTPUT_DIR / "gender_threshold.csv", index=False, encoding="utf-8-sig")
    print("[规则发现] 分性别阈值扫描：")
    print(res.to_string(index=False))
    return res


def ablation_study(plt):
    """
    特征消融：分别去掉血红蛋白、去掉形态学指标（MCH/MCHC/MCV）、
    只保留形态学指标，对比随机森林的表现。
    """
    from sklearn.ensemble import RandomForestClassifier

    df, X_train, X_test, y_train, y_test = get_clean_data()

    scenarios = {
        "全部特征": FEATURE_COLS,
        "去掉血红蛋白": [c for c in FEATURE_COLS if c != "Hemoglobin"],
        "去掉形态学指标(MCH/MCHC/MCV)": ["Gender", "Hemoglobin"],
        "仅形态学指标(无血红蛋白)": ["MCH", "MCHC", "MCV"],
        "仅血红蛋白": ["Hemoglobin"],
        "仅血红蛋白+性别": ["Gender", "Hemoglobin"],
    }

    rows = []
    for name, cols in scenarios.items():
        model = RandomForestClassifier(n_estimators=200, random_state=RANDOM_STATE, n_jobs=-1)
        model.fit(X_train[cols], y_train)
        prob = model.predict_proba(X_test[cols])[:, 1]
        pred = (prob >= 0.5).astype(int)
        rows.append({
            "方案": name,
            "特征数": len(cols),
            "准确率": round(accuracy_score(y_test, pred), 4),
            "F1": round(f1_score(y_test, pred), 4),
            "AUC": round(roc_auc_score(y_test, prob), 4),
        })

    res = pd.DataFrame(rows)
    res.to_csv(OUTPUT_DIR / "ablation.csv", index=False, encoding="utf-8-sig")
    print("[消融实验]")
    print(res.to_string(index=False))

    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(res))
    ax.bar(x - 0.2, res["准确率"], 0.4, label="准确率", color="#2A6F97")
    ax.bar(x + 0.2, res["AUC"], 0.4, label="AUC", color="#D1495B")
    ax.set_xticks(x)
    ax.set_xticklabels(res["方案"], rotation=18, ha="right", fontsize=9)
    ax.set_ylim(0, 1.08)
    ax.set_title("特征消融实验")
    ax.legend()
    fig.savefig(FIG_DIR / "fig10_ablation.png")
    plt.close(fig)
    return res


def run_analysis():
    plt = setup_matplotlib()
    df, X_train, X_test, y_train, y_test = get_clean_data()

    rules = discover_rules(X_train, y_train, X_test, y_test, plt)
    gt = gender_threshold_analysis(df)
    ab = ablation_study(plt)

    result = {"rule_discovery": rules,
              "gender_threshold": gt.to_dict(orient="records"),
              "ablation": ab.to_dict(orient="records")}
    (OUTPUT_DIR / "rule_analysis.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    run_analysis()
