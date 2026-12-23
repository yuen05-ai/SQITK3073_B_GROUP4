from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

FEATURES_CAT = ["Department", "BusinessTravel"]
FEATURES_NUM = ["Salary", "YearsAtCompany"]
FEATURES_BIN = ["OverTimeFlag"]
FEATURE_COLS = FEATURES_CAT + FEATURES_NUM + FEATURES_BIN


def resolve_db_path() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parent / "hr_project.db",
        here.parent.parent / "hr_project.db",
        here.parent.parent.parent / "hr_project.db",
        Path.cwd() / "hr_project.db",
        Path.cwd() / "BAP_GP" / "hr_project.db",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "Could not find hr_project.db. Checked: " + ", ".join(str(p) for p in candidates)
    )


def risk_tier(prob: float) -> str:
    if prob >= 0.60:
        return "High"
    if prob >= 0.30:
        return "Medium"
    return "Low"


def _to_binary_flag(series: pd.Series) -> pd.Series:
    mapped = series.replace({"Yes": 1, "No": 0, "yes": 1, "no": 0, True: 1, False: 0})
    return pd.to_numeric(mapped, errors="coerce").fillna(0).astype(int)


def _normalize_employee_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    if "AttritionFlag" in out.columns:
        out["AttritionFlag"] = _to_binary_flag(out["AttritionFlag"])
    elif "Attrition" in out.columns:
        out["AttritionFlag"] = _to_binary_flag(out["Attrition"])
    else:
        out["AttritionFlag"] = 0

    if "OverTimeFlag" in out.columns:
        out["OverTimeFlag"] = _to_binary_flag(out["OverTimeFlag"])
    elif "OverTime" in out.columns:
        out["OverTimeFlag"] = _to_binary_flag(out["OverTime"])
    else:
        out["OverTimeFlag"] = 0

    if "EmployeeID" not in out.columns:
        out["EmployeeID"] = [f"EMP-{i + 1}" for i in range(len(out))]
    else:
        out["EmployeeID"] = out["EmployeeID"].fillna("UNKNOWN").astype(str).str.strip()

    if "JobRole" not in out.columns:
        out["JobRole"] = "Unknown"
    else:
        out["JobRole"] = out["JobRole"].fillna("Unknown").astype(str).str.strip()

    for col in FEATURES_CAT:
        if col not in out.columns:
            out[col] = "Unknown"
        out[col] = out[col].fillna("Unknown").astype(str).str.strip()

    for col in FEATURES_NUM:
        if col not in out.columns:
            out[col] = 0.0
        out[col] = pd.to_numeric(out[col], errors="coerce")
        median_val = out[col].median()
        out[col] = out[col].fillna(0.0 if pd.isna(median_val) else float(median_val))

    return out


def load_and_score_module2(
    db_path: Path | str | None = None,
) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    resolved_db = Path(db_path) if db_path is not None else resolve_db_path()

    with sqlite3.connect(resolved_db) as conn:
        raw_df = pd.read_sql_query("SELECT * FROM employee", conn)

    df = _normalize_employee_df(raw_df)

    X = df[FEATURE_COLS].copy()
    y = df["AttritionFlag"].copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), FEATURES_CAT),
            ("num", StandardScaler(), FEATURES_NUM),
            ("bin", "passthrough", FEATURES_BIN),
        ]
    )

    clf = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("model", LogisticRegression(max_iter=1000)),
        ]
    )

    clf.fit(X_train, y_train)

    y_prob = clf.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.50).astype(int)

    fpr, tpr, _ = roc_curve(y_test, y_prob)
    cm = confusion_matrix(y_test, y_pred)

    metrics: dict[str, Any] = {
        "roc_auc": float(roc_auc_score(y_test, y_prob)),
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
        "confusion_matrix": cm,
        "fpr": fpr,
        "tpr": tpr,
        "n_test": int(len(y_test)),
        "n_left_test": int((y_test == 1).sum()),
        "n_active_test": int((y_test == 0).sum()),
        "db_path": str(resolved_db),
    }

    ohe = clf.named_steps["prep"].named_transformers_["cat"]
    ohe_names = list(ohe.get_feature_names_out(FEATURES_CAT))
    feature_names = ohe_names + FEATURES_NUM + FEATURES_BIN
    coefs = clf.named_steps["model"].coef_[0]

    coef_df = pd.DataFrame(
        {
            "feature": feature_names,
            "log_odds": coefs,
            "odds_ratio": np.exp(coefs),
        }
    ).sort_values("log_odds", ascending=False)

    scored_test = df.loc[X_test.index].copy()
    scored_test["predicted_prob"] = y_prob
    scored_test["risk_tier"] = scored_test["predicted_prob"].apply(risk_tier)

    scored_active = df[df["AttritionFlag"] == 0].copy()
    scored_active["predicted_prob"] = clf.predict_proba(scored_active[FEATURE_COLS])[:, 1]
    scored_active["risk_tier"] = scored_active["predicted_prob"].apply(risk_tier)

    return metrics, coef_df, scored_test, scored_active


if __name__ == "__main__":
    metrics, coef_df, scored_test, _ = load_and_score_module2()
    print(f"DB used: {metrics['db_path']}")
    print(
        f"Test rows: {metrics['n_test']} "
        f"(Active/Stayed: {metrics['n_active_test']}, Left: {metrics['n_left_test']})"
    )
    print(f"ROC-AUC:   {metrics['roc_auc']:.4f}")
    print(f"Accuracy:  {metrics['accuracy']:.4f}")
    print(f"Precision: {metrics['precision']:.4f}")
    print(f"Recall:    {metrics['recall']:.4f}")
    print(f"F1-score:  {metrics['f1']:.4f}")
    print("Confusion Matrix:\n", metrics["confusion_matrix"])
    print("\nTop 5 Highest Predicted Risk (Test):")
    print(
        scored_test.sort_values("predicted_prob", ascending=False)[
            ["EmployeeID", "Department", "OverTimeFlag", "predicted_prob", "risk_tier"]
        ]
        .head(5)
        .to_string(index=False)
    )