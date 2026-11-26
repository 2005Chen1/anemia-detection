# -*- coding: utf-8 -*-
"""
模型训练模块
==============
流程：
1. 构建 5 个候选模型（逻辑回归 / 随机森林 / 梯度提升 / SVM / KNN）；
2. 在训练集上做 5 折分层交叉验证，横向比较；
3. 对表现最好的模型做网格搜索调参；
4. 用全部训练数据重训最终模型并保存。
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from config import CV_FOLDS, MODEL_DIR, OUTPUT_DIR, RANDOM_STATE
from data_prep import get_clean_data

SCORING = {
    "accuracy": "accuracy",
    "precision": "precision",
    "recall": "recall",
    "f1": "f1",
    "roc_auc": "roc_auc",
}


def build_models() -> dict:
    """
    返回 {模型名: (Pipeline, 参数网格)}。
    距离/梯度敏感的模型（LR、SVM、KNN）前面统一接标准化，
    树模型不需要标准化。
    """
    return {
        "逻辑回归": (
            Pipeline([("scaler", StandardScaler()),
                      ("clf", LogisticRegression(max_iter=2000, random_state=RANDOM_STATE))]),
            {"clf__C": [0.01, 0.1, 1, 10], "clf__penalty": ["l2"]},
        ),
        "随机森林": (
            Pipeline([("clf", RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1))]),
            {"clf__n_estimators": [200, 400],
             "clf__max_depth": [None, 6, 10],
             "clf__min_samples_split": [2, 5]},
        ),
        "梯度提升": (
            Pipeline([("clf", GradientBoostingClassifier(random_state=RANDOM_STATE))]),
            {"clf__n_estimators": [100, 200],
             "clf__learning_rate": [0.05, 0.1],
             "clf__max_depth": [2, 3]},
        ),
        "支持向量机": (
            # sklearn 1.9 起 SVC(probability=True) 被弃用（1.11 移除），改用显式校准
            Pipeline([("scaler", StandardScaler()),
                      ("clf", CalibratedClassifierCV(
                          SVC(random_state=RANDOM_STATE), ensemble=False))]),
            {"clf__estimator__C": [0.5, 1, 5],
             "clf__estimator__gamma": ["scale", 0.1],
             "clf__estimator__kernel": ["rbf"]},
        ),
        "K近邻": (
            Pipeline([("scaler", StandardScaler()),
                      ("clf", KNeighborsClassifier())]),
            {"clf__n_neighbors": [3, 5, 7, 11], "clf__weights": ["uniform", "distance"]},
        ),
    }


def cross_validate_models(X_train, y_train) -> pd.DataFrame:
    """5 折分层交叉验证，返回各模型各指标的均值±标准差。"""
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    rows = []
    for name, (pipe, _) in build_models().items():
        res = cross_validate(pipe, X_train, y_train, cv=cv, scoring=SCORING, n_jobs=-1)
        row = {"模型": name}
        for metric in SCORING:
            scores = res[f"test_{metric}"]
            row[f"{metric}_均值"] = round(float(np.mean(scores)), 4)
            row[f"{metric}_标准差"] = round(float(np.std(scores)), 4)
        rows.append(row)
        print(f"  {name:<6s} AUC={row['roc_auc_均值']:.4f}  F1={row['f1_均值']:.4f}  "
              f"Acc={row['accuracy_均值']:.4f}")

    df = pd.DataFrame(rows).sort_values("roc_auc_均值", ascending=False)
    df.to_csv(OUTPUT_DIR / "cv_results.csv", index=False, encoding="utf-8-sig")
    return df


def tune_best_model(best_name: str, X_train, y_train):
    """对交叉验证中最好的模型做网格搜索（以 ROC-AUC 为优化目标）。"""
    pipe, grid = build_models()[best_name]
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    print(f"[调参] {best_name}，参数组合数 = {int(np.prod([len(v) for v in grid.values()]))}")
    search = GridSearchCV(pipe, grid, scoring="roc_auc", cv=cv, n_jobs=-1, refit=True)
    search.fit(X_train, y_train)
    print(f"[调参] 最优参数：{search.best_params_}")
    print(f"[调参] 交叉验证最优 AUC：{search.best_score_:.4f}")
    return search.best_estimator_, search.best_params_, float(search.best_score_)


def train_all():
    """完整训练流程，返回 (最终模型, 交叉验证结果表, 调参信息)。"""
    _, X_train, X_test, y_train, y_test = get_clean_data()
    print(f"[训练] 训练集 {X_train.shape[0]} 条，测试集 {X_test.shape[0]} 条")

    print("[训练] 5 折交叉验证：")
    cv_df = cross_validate_models(X_train, y_train)

    best_name = cv_df.iloc[0]["模型"]
    best_model, best_params, best_score = tune_best_model(best_name, X_train, y_train)

    joblib.dump(best_model, MODEL_DIR / "best_model.joblib")
    meta = {
        "best_model": best_name,
        "best_params": {k: str(v) for k, v in best_params.items()},
        "cv_roc_auc": best_score,
        "features": list(X_train.columns),
    }
    (OUTPUT_DIR / "model_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[训练] 已保存模型：{MODEL_DIR / 'best_model.joblib'}")
    return best_model, cv_df, meta


if __name__ == "__main__":
    train_all()
