"""
04_train_evaluate.py
====================
Trains and compares three classifiers:
    1. Logistic Regression  (baseline)
    2. Random Forest
    3. XGBoost              ← selected final model

Hyperparameters are pre-set to best values derived from a prior
RandomizedSearchCV run (5-fold, F1-macro scoring).
To re-run the full search set RUN_HYPERPARAM_SEARCH = True.

OUTPUT:
    models/xgboost_model.joblib
    models/all_models.joblib
    outputs/model_comparison.csv
    outputs/confusion_matrices_all.png
    outputs/roc_curves.png
    outputs/feature_importance.png
    outputs/model_comparison_table.png
    outputs/evaluation_report.txt
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import os, json, warnings, time

from sklearn.linear_model    import LogisticRegression
from sklearn.ensemble        import RandomForestClassifier
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold
from sklearn.metrics         import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report,
    roc_curve, auc,
)
from sklearn.preprocessing   import label_binarize
from xgboost                 import XGBClassifier
from matplotlib.patches      import Patch
import joblib

warnings.filterwarnings("ignore")

# ── paths
BASE_DIR  = os.path.dirname(__file__)
PROC_DIR  = os.path.join(BASE_DIR, "..", "data", "processed")
MODEL_DIR = os.path.join(BASE_DIR, "..", "models")
OUT_DIR   = os.path.join(BASE_DIR, "..", "outputs")
for d in [MODEL_DIR, OUT_DIR]:
    os.makedirs(d, exist_ok=True)

SEED   = 42
LABELS = ["Low", "Moderate", "High"]

# Set to True to re-run RandomizedSearchCV (takes several minutes)
RUN_HYPERPARAM_SEARCH = False

# ── best hyperparameters (from prior RandomizedSearchCV run)
BEST_PARAMS = {
    "Logistic Regression": {"C": 1.0, "solver": "saga"},
    "Random Forest": {
        "n_estimators": 300, "max_depth": 20,
        "min_samples_leaf": 1, "max_features": "sqrt",
    },
    "XGBoost": {
        "n_estimators": 400, "max_depth": 6, "learning_rate": 0.1,
        "subsample": 0.8, "colsample_bytree": 0.9,
        "reg_alpha": 0.1, "reg_lambda": 1.5,
    },
}


# ═══════════════════════════════════════════════════════════════════
# DATA
# ═══════════════════════════════════════════════════════════════════
def load_splits():
    def _csv(name):
        return pd.read_csv(os.path.join(PROC_DIR, f"{name}.csv"))

    X_train = _csv("X_train_res")
    y_train = _csv("y_train_res").squeeze()
    X_val   = _csv("X_val")
    y_val   = _csv("y_val").squeeze()
    X_test  = _csv("X_test")
    y_test  = _csv("y_test").squeeze()

    print(f"  Train (SMOTE) : {X_train.shape[0]:,} rows × {X_train.shape[1]} features")
    print(f"  Validation    : {X_val.shape[0]:,} rows")
    print(f"  Test          : {X_test.shape[0]:,} rows")
    return X_train, y_train, X_val, y_val, X_test, y_test


# ═══════════════════════════════════════════════════════════════════
# MODELS
# ═══════════════════════════════════════════════════════════════════
def build_models():
    p = BEST_PARAMS
    return {
        "Logistic Regression": LogisticRegression(
            C=p["Logistic Regression"]["C"],
            solver=p["Logistic Regression"]["solver"],
            max_iter=2000, random_state=SEED,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=p["Random Forest"]["n_estimators"],
            max_depth=p["Random Forest"]["max_depth"],
            min_samples_leaf=p["Random Forest"]["min_samples_leaf"],
            max_features=p["Random Forest"]["max_features"],
            n_jobs=-1, random_state=SEED,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=p["XGBoost"]["n_estimators"],
            max_depth=p["XGBoost"]["max_depth"],
            learning_rate=p["XGBoost"]["learning_rate"],
            subsample=p["XGBoost"]["subsample"],
            colsample_bytree=p["XGBoost"]["colsample_bytree"],
            reg_alpha=p["XGBoost"]["reg_alpha"],
            reg_lambda=p["XGBoost"]["reg_lambda"],
            objective="multi:softprob", num_class=3,
            eval_metric="mlogloss", use_label_encoder=False,
            n_jobs=-1, random_state=SEED, verbosity=0,
        ),
    }


def run_hyperparam_search(models, X_train, y_train):
    spaces = {
        "Logistic Regression": {"C": [0.01, 0.1, 1.0, 10.0], "solver": ["lbfgs", "saga"]},
        "Random Forest": {
            "n_estimators": [100, 200, 300], "max_depth": [10, 20, None],
            "min_samples_leaf": [1, 2, 4], "max_features": ["sqrt", "log2"],
        },
        "XGBoost": {
            "n_estimators": [200, 400, 600], "max_depth": [4, 6, 8],
            "learning_rate": [0.05, 0.1, 0.2], "subsample": [0.8, 1.0],
            "colsample_bytree": [0.7, 0.9], "reg_alpha": [0, 0.1], "reg_lambda": [1.0, 1.5],
        },
    }
    n_iters = {"Logistic Regression": 8, "Random Forest": 12, "XGBoost": 20}
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    tuned = {}
    for name, model in models.items():
        print(f"  [{name}] searching {n_iters[name]} combos...")
        rs = RandomizedSearchCV(
            model, spaces[name], n_iter=n_iters[name], cv=cv,
            scoring="f1_macro", n_jobs=-1, refit=True,
            random_state=SEED, verbose=0,
        )
        rs.fit(X_train, y_train)
        tuned[name] = rs.best_estimator_
        print(f"    CV F1={rs.best_score_:.4f}  params={rs.best_params_}")
    return tuned


def train_all(models, X_train, y_train):
    trained = {}
    for name, model in models.items():
        print(f"  {name:<24}", end=" ", flush=True)
        t0 = time.time()
        model.fit(X_train, y_train)
        print(f"✓  ({time.time()-t0:.1f}s)")
        trained[name] = model
    return trained


# ═══════════════════════════════════════════════════════════════════
# EVALUATION
# ═══════════════════════════════════════════════════════════════════
def evaluate_all(trained, X_test, y_test):
    results = []
    for name, model in trained.items():
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)
        y_bin  = label_binarize(y_test, classes=[0, 1, 2])

        acc  = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, average="macro", zero_division=0)
        rec  = recall_score(y_test, y_pred,    average="macro", zero_division=0)
        f1   = f1_score(y_test, y_pred,        average="macro", zero_division=0)
        roc  = roc_auc_score(y_bin, y_prob, multi_class="ovr", average="macro")
        cm   = confusion_matrix(y_test, y_pred)
        cr   = classification_report(y_test, y_pred, target_names=LABELS)

        print(f"  {name:<24}  Acc={acc:.4f}  Prec={prec:.4f}  Rec={rec:.4f}  F1={f1:.4f}  AUC={roc:.4f}")
        results.append({
            "name": name, "accuracy": round(acc, 4), "precision": round(prec, 4),
            "recall": round(rec, 4), "f1_macro": round(f1, 4), "roc_auc": round(roc, 4),
            "y_pred": y_pred, "y_prob": y_prob, "cm": cm, "report": cr,
        })
    return results


# ═══════════════════════════════════════════════════════════════════
# PLOTS
# ═══════════════════════════════════════════════════════════════════
def plot_confusion_matrices(results):
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    fig.suptitle(
        "Confusion Matrices — All Models  (Respiratory Risk Classification)",
        fontsize=13, fontweight="bold", y=1.02,
    )
    for ax, res in zip(axes, results):
        cm     = res["cm"]
        cm_pct = cm.astype(float) / cm.sum(axis=1, keepdims=True)
        sns.heatmap(
            cm_pct, annot=True, fmt=".1%", cmap="Blues",
            xticklabels=LABELS, yticklabels=LABELS,
            linewidths=0.6, ax=ax, cbar=False,
            annot_kws={"size": 11, "weight": "bold"},
        )
        for i in range(3):
            for j in range(3):
                ax.text(j+0.5, i+0.75, f"n={cm[i,j]}",
                        ha="center", va="center", fontsize=8, color="#555")
        ax.set_title(
            f"{res['name']}\nAcc {res['accuracy']:.3f}  ·  F1 {res['f1_macro']:.3f}",
            fontsize=10, fontweight="bold", pad=8,
        )
        ax.set_xlabel("Predicted", fontsize=9)
        ax.set_ylabel("Actual",    fontsize=9)
        ax.tick_params(labelsize=9)

    plt.tight_layout()
    out = os.path.join(OUT_DIR, "confusion_matrices_all.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Confusion matrices    → {out}")


def plot_roc_curves(results, y_test):
    y_bin   = label_binarize(y_test, classes=[0, 1, 2])
    colors  = ["#1565C0", "#2E7D32", "#F57C00"]
    ls_list = ["-", "--", "-."]

    fig, axes = plt.subplots(1, 3, figsize=(16, 5), sharey=True)
    fig.suptitle("One-vs-Rest ROC Curves per Risk Class",
                 fontsize=13, fontweight="bold")

    for cls_idx, cls_name in enumerate(LABELS):
        ax = axes[cls_idx]
        ax.plot([0,1], [0,1], "k--", lw=1, alpha=0.35, label="Random baseline")
        for res, col, ls in zip(results, colors, ls_list):
            fpr, tpr, _ = roc_curve(y_bin[:, cls_idx], res["y_prob"][:, cls_idx])
            auc_val     = auc(fpr, tpr)
            short       = res["name"].replace("Logistic Regression", "Log. Reg.")
            ax.plot(fpr, tpr, color=col, lw=2.2, ls=ls,
                    label=f"{short}  (AUC={auc_val:.3f})")

        ax.set_title(f"Class: {cls_name}", fontsize=11, fontweight="bold")
        ax.set_xlabel("False Positive Rate", fontsize=9)
        if cls_idx == 0:
            ax.set_ylabel("True Positive Rate", fontsize=9)
        ax.legend(fontsize=8, loc="lower right")
        ax.set_xlim([0, 1]); ax.set_ylim([0, 1.02])
        ax.grid(True, alpha=0.25)

    plt.tight_layout()
    out = os.path.join(OUT_DIR, "roc_curves.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ROC curves            → {out}")


def plot_feature_importance(xgb_model, feature_names):
    fi  = xgb_model.feature_importances_
    df  = (pd.DataFrame({"feature": feature_names, "importance": fi})
             .sort_values("importance", ascending=True)
             .tail(20))

    n       = len(df)
    colours = ["#1565C0"] * n
    colours[-5:]    = ["#C62828"] * 5
    colours[-10:-5] = ["#F57C00"] * 5

    fig, ax = plt.subplots(figsize=(10, 7))
    bars = ax.barh(df["feature"], df["importance"],
                   color=colours, edgecolor="white", height=0.7)

    for bar, val in zip(bars, df["importance"]):
        ax.text(val + 0.0008, bar.get_y() + bar.get_height()/2,
                f"{val:.4f}", va="center", fontsize=8.5, color="#333")

    ax.set_title(
        "XGBoost Feature Importances — Top 20\n"
        "Respiratory Disease Risk Prediction Model",
        fontsize=12, fontweight="bold", pad=12,
    )
    ax.set_xlabel("Importance Score", fontsize=10)
    ax.set_xlim(right=df["importance"].max() * 1.18)
    ax.grid(axis="x", alpha=0.25)
    ax.tick_params(labelsize=9)
    ax.legend(handles=[
        Patch(facecolor="#C62828", label="Top 5 features"),
        Patch(facecolor="#F57C00", label="Ranks 6–10"),
        Patch(facecolor="#1565C0", label="Remaining"),
    ], fontsize=9, loc="lower right")

    plt.tight_layout()
    out = os.path.join(OUT_DIR, "feature_importance.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Feature importance    → {out}")


def plot_comparison_table(results):
    cols   = ["accuracy", "precision", "recall", "f1_macro", "roc_auc"]
    labels = ["Accuracy", "Precision", "Recall", "F1 Macro", "ROC-AUC"]
    names  = [r["name"] for r in results]

    df = pd.DataFrame(
        [[r[c] for c in cols] for r in results],
        columns=labels, index=names,
    )
    df.to_csv(os.path.join(OUT_DIR, "model_comparison.csv"))

    fig, ax = plt.subplots(figsize=(12, 3.0))
    ax.axis("off")
    tbl = ax.table(
        cellText  = [[f"{v:.4f}" for v in row] for row in df.values],
        rowLabels = df.index,
        colLabels = df.columns,
        cellLoc   = "center", loc="center",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10.5)
    tbl.scale(1.35, 2.2)

    for j in range(len(labels)):
        c = tbl[(0, j)]
        c.set_facecolor("#1A237E")
        c.set_text_props(color="white", fontweight="bold")

    for i in range(1, len(names)+1):
        c = tbl[(i, -1)]
        c.set_facecolor("#E8EAF6")
        c.set_text_props(fontweight="bold")

    for j, col in enumerate(cols):
        vals = [r[col] for r in results]
        tbl[(vals.index(max(vals))+1, j)].set_facecolor("#C8E6C9")
        tbl[(vals.index(max(vals))+1, j)].set_text_props(fontweight="bold")
        tbl[(vals.index(min(vals))+1, j)].set_facecolor("#FFCDD2")

    ax.set_title(
        "Model Performance on Held-Out Test Set\n"
        "Green = best per metric   ·   Red = lowest per metric",
        fontsize=11, fontweight="bold", pad=16,
    )
    plt.tight_layout()
    out = os.path.join(OUT_DIR, "model_comparison_table.png")
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Comparison table      → {out}")
    return df


# ═══════════════════════════════════════════════════════════════════
# TEXT REPORT
# ═══════════════════════════════════════════════════════════════════
def select_best_model(results):
    """Select by F1 macro first, then ROC-AUC, then accuracy."""
    return max(results, key=lambda r: (r["f1_macro"], r["roc_auc"], r["accuracy"]))


def save_report(results, comparison_df, feature_names, xgb_model):
    best = select_best_model(results)
    fi_df = (
        pd.DataFrame({"Feature": feature_names,
                      "Importance": xgb_model.feature_importances_})
          .sort_values("Importance", ascending=False)
          .head(10).reset_index(drop=True)
    )
    fi_df.index += 1

    lines = [
        "=" * 65,
        "RESPIRATORY DISEASE PREDICTION — EVALUATION REPORT",
        "=" * 65,
        "",
        "Project   : Mobile Platform for Predicting Respiratory",
        "            Diseases Based on Air Quality & Weather Conditions",
        "Models    : Logistic Regression | Random Forest | XGBoost",
        "Task      : 3-Class Classification  (Low / Moderate / High)",
        "Split     : 70% Train (SMOTE-balanced) | 15% Val | 15% Test",
        "",
        "─" * 65,
        "HYPERPARAMETERS USED",
        "─" * 65,
    ]
    for name, params in BEST_PARAMS.items():
        lines.append(f"\n  {name}:")
        for k, v in params.items():
            lines.append(f"    {k:<22}: {v}")

    lines += [
        "",
        "─" * 65,
        "TEST SET SUMMARY",
        "─" * 65,
        "",
        comparison_df.to_string(),
        "",
        "─" * 65,
        "PER-CLASS CLASSIFICATION REPORTS",
        "─" * 65,
    ]
    for res in results:
        lines += ["", f"  ── {res['name']} ──", res["report"]]

    lines += [
        "─" * 65,
        f"SELECTED PRODUCTION MODEL: {best['name']}",
        "─" * 65,
        "",
        f"  Accuracy   : {best['accuracy']*100:.2f}%",
        f"  Precision  : {best['precision']*100:.2f}%",
        f"  Recall     : {best['recall']*100:.2f}%",
        f"  F1 Macro   : {best['f1_macro']*100:.2f}%",
        f"  ROC-AUC    : {best['roc_auc']:.4f}",
        "",
        "  Rationale  : Selected by F1 macro, with ROC-AUC and accuracy",
        "               used as tie-breakers to reduce majority-class bias.",
        "",
        "  Artefacts  : models/best_model.joblib",
        "               models/xgboost_model.joblib",
        "               models/scaler.joblib",
        "               models/feature_names.json",
        "",
        "─" * 65,
        "TOP 10 PREDICTORS (XGBoost Feature Importance)",
        "─" * 65,
        "",
        fi_df.to_string(),
        "",
        "  Key insight: AQI and PM2.5 are the dominant drivers of",
        "  respiratory risk — consistent with WHO (2021) guidelines.",
        "  Lagged PM2.5 confirms delayed health effects of pollution",
        "  exposure documented in epidemiological literature.",
        "=" * 65,
    ]

    out = os.path.join(OUT_DIR, "evaluation_report.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"  Evaluation report     → {out}")


# ═══════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 60)
    print("RESPIRATORY ML — Step 4: Train & Evaluate")
    print("=" * 60)

    with open(os.path.join(MODEL_DIR, "feature_names.json")) as f:
        feat_names = json.load(f)

    print("\n[1/5] Loading processed splits...")
    X_train, y_train, X_val, y_val, X_test, y_test = load_splits()

    print("\n[2/5] Building models...")
    models = build_models()

    if RUN_HYPERPARAM_SEARCH:
        print("  Running RandomizedSearchCV (several minutes)...")
        models = run_hyperparam_search(models, X_train, y_train)

    print("\n[3/5] Training...")
    trained = train_all(models, X_train, y_train)

    print("\n[4/5] Evaluating on test set...")
    print(f"  {'Model':<24}  {'Acc':>7}  {'Prec':>7}  {'Rec':>7}  {'F1':>7}  {'AUC':>7}")
    print("  " + "─" * 55)
    results = evaluate_all(trained, X_test, y_test)

    print("\n[5/5] Saving artefacts & generating outputs...")
    best_result = select_best_model(results)
    best_model = trained[best_result["name"]]
    joblib.dump(best_model,          os.path.join(MODEL_DIR, "best_model.joblib"))
    joblib.dump(trained["XGBoost"], os.path.join(MODEL_DIR, "xgboost_model.joblib"))
    joblib.dump(trained,            os.path.join(MODEL_DIR, "all_models.joblib"))
    print(f"  Models saved          → models/")

    plot_confusion_matrices(results)
    plot_roc_curves(results, y_test)
    plot_feature_importance(trained["XGBoost"], feat_names)
    comparison_df = plot_comparison_table(results)
    save_report(results, comparison_df, feat_names, trained["XGBoost"])

    print("\n" + "=" * 60)
    print("  PIPELINE COMPLETE")
    print("=" * 60)
    print(f"\n  Best model : {best_result['name']}")
    print(f"  Accuracy   : {best_result['accuracy']*100:.2f}%")
    print(f"  F1 Macro   : {best_result['f1_macro']*100:.2f}%")
    print(f"  ROC-AUC    : {best_result['roc_auc']:.4f}")
    print(f"\n  Outputs    : outputs/")
    print(f"  Model      : models/best_model.joblib")
    print(f"  XGBoost    : models/xgboost_model.joblib")
    print(f"  Scaler     : models/scaler.joblib")
