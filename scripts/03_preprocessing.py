"""
03_preprocessing.py
===================
Full data preprocessing pipeline:
  1. Load raw combined dataset
  2. Handle missing values (rolling median imputation)
  3. Remove outliers (IQR method)
  4. Encode categorical variables
  5. Scale numerical features (StandardScaler)
  6. Address class imbalance (SMOTE)
  7. Train/validation/test split (stratified)
  8. Save processed artefacts

OUTPUT:
    data/processed/X_train.csv, X_val.csv, X_test.csv
    data/processed/y_train.csv, y_val.csv, y_test.csv
    data/processed/X_train_res.csv, y_train_res.csv  (SMOTE resampled)
    models/scaler.joblib
    models/feature_names.json
    outputs/preprocessing_report.txt
"""

import pandas as pd
import numpy as np
import os, json, warnings
from sklearn.model_selection import train_test_split
from sklearn.preprocessing   import StandardScaler
from imblearn.over_sampling  import SMOTE
import joblib

warnings.filterwarnings("ignore")

BASE_DIR     = os.path.dirname(__file__)
DATA_DIR     = os.path.join(BASE_DIR, "..", "data")
PROC_DIR     = os.path.join(DATA_DIR, "processed")
MODEL_DIR    = os.path.join(BASE_DIR, "..", "models")
OUTPUT_DIR   = os.path.join(BASE_DIR, "..", "outputs")
for d in [PROC_DIR, MODEL_DIR, OUTPUT_DIR]:
    os.makedirs(d, exist_ok=True)

SEED         = 42
TARGET_COL   = "risk_label"
DROP_COLS    = ["date", "lat", "lon", "state", "city", "geopolitical_zone", "season", "source_profile", TARGET_COL]

NUMERICAL_FEATURES = [
    "pm25", "pm10", "no2", "so2", "co", "o3", "aqi",
    "temp_c", "humidity", "wind_speed", "pressure_hpa",
    "poll_load_idx", "temp_hum_idx", "pm25_lag1", "pm25_lag2", "aqi_lag1",
]
CATEGORICAL_FEATURES = ["season_dry"]    # after one-hot


# ─── LOAD ──────────────────────────────────────────────────────────────────────
def load_data() -> pd.DataFrame:
    path = os.path.join(DATA_DIR, "training_dataset.csv")
    if not os.path.exists(path):
        path = os.path.join(DATA_DIR, "raw_combined.csv")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"raw_combined.csv not found at {path}.\n"
            "Run 02_build_training_dataset.py (or 01_data_collection.py) first."
        )
    df = pd.read_csv(path, parse_dates=["date"])
    print(f"  Loaded : {df.shape[0]:,} rows × {df.shape[1]} cols")
    return df


# ─── MISSING VALUE IMPUTATION ──────────────────────────────────────────────────
def impute_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Rolling median imputation per city, per column."""
    df = df.copy().sort_values(["city", "date"]).reset_index(drop=True)
    miss_before = df[NUMERICAL_FEATURES].isnull().sum().sum()

    for city in df["city"].unique():
        mask = df["city"] == city
        city_slice = df.loc[mask, NUMERICAL_FEATURES].copy()
        # Rolling median with window=7 days, then forward/backward fill residuals
        rolled = (
            city_slice
            .rolling(window=7, min_periods=1, center=True)
            .median()
        )
        city_slice = city_slice.fillna(rolled)
        city_slice = city_slice.ffill().bfill()
        df.loc[mask, NUMERICAL_FEATURES] = city_slice

    miss_after = df[NUMERICAL_FEATURES].isnull().sum().sum()
    print(f"  Missing values  : {miss_before} → {miss_after} (after imputation)")
    return df


# ─── OUTLIER REMOVAL ──────────────────────────────────────────────────────────
def remove_outliers(df: pd.DataFrame, threshold: float = 3.5) -> pd.DataFrame:
    """
    IQR-based outlier removal. Observations beyond threshold × IQR
    are removed unless they are in city-specific known pollution spike cols.
    """
    df_clean   = df.copy()
    rows_before = len(df_clean)
    outlier_mask = pd.Series(False, index=df_clean.index)

    for col in NUMERICAL_FEATURES:
        q1  = df_clean[col].quantile(0.25)
        q3  = df_clean[col].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - threshold * iqr
        upper = q3 + threshold * iqr
        col_mask = (df_clean[col] < lower) | (df_clean[col] > upper)
        outlier_mask |= col_mask

    df_clean = df_clean[~outlier_mask]
    removed  = rows_before - len(df_clean)
    print(f"  Outliers removed: {removed:,} rows ({removed/rows_before*100:.2f}%)")
    return df_clean.reset_index(drop=True)


# ─── FEATURE ENGINEERING ──────────────────────────────────────────────────────
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add / transform features, one-hot encode categoricals."""
    df = df.copy()

    # Encode season
    df["season_dry"] = (df["season"] == "dry").astype(int)

    # Month as cyclical encoding (sine/cosine) to capture seasonality
    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)

    # Location encodings (ordinal for tree models)
    if "state" in df.columns:
        state_map = {c: i for i, c in enumerate(sorted(df["state"].unique()))}
        df["state_enc"] = df["state"].map(state_map)
    city_map = {c: i for i, c in enumerate(sorted(df["city"].unique()))}
    df["city_enc"] = df["city"].map(city_map)
    if "geopolitical_zone" in df.columns:
        zone_dummies = pd.get_dummies(df["geopolitical_zone"], prefix="zone", dtype=int)
        df = pd.concat([df, zone_dummies], axis=1)

    # AQI category (ordinal bin — additional signal for tree splits)
    df["aqi_cat"] = pd.cut(
        df["aqi"],
        bins   = [0, 50, 100, 150, 200, 300, 500],
        labels = [0, 1, 2, 3, 4, 5]
    ).astype(float)

    return df


def get_feature_columns(df: pd.DataFrame) -> list:
    all_feats = [c for c in df.columns if c not in DROP_COLS + ["month"]]
    return all_feats


# ─── TRAIN / VAL / TEST SPLIT ─────────────────────────────────────────────────
def split_data(X: pd.DataFrame, y: pd.Series):
    """Stratified 70 / 15 / 15 split."""
    X_train, X_tmp, y_train, y_tmp = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=SEED
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_tmp, y_tmp, test_size=0.50, stratify=y_tmp, random_state=SEED
    )
    print(f"  Train size      : {len(X_train):,} rows")
    print(f"  Val size        : {len(X_val):,}  rows")
    print(f"  Test size       : {len(X_test):,} rows")
    return X_train, X_val, X_test, y_train, y_val, y_test


# ─── SCALING ──────────────────────────────────────────────────────────────────
def scale_features(X_train, X_val, X_test, feature_cols):
    """
    Fit StandardScaler on training set only; transform all splits.
    Scaler is saved to models/ for use at inference time in the FastAPI backend.
    """
    scaler       = StandardScaler()
    num_cols     = [c for c in feature_cols if X_train[c].dtype in [np.float64, np.int64, float, int]]

    X_train_sc   = X_train.copy()
    X_val_sc     = X_val.copy()
    X_test_sc    = X_test.copy()

    X_train_sc[num_cols] = scaler.fit_transform(X_train[num_cols])
    X_val_sc[num_cols]   = scaler.transform(X_val[num_cols])
    X_test_sc[num_cols]  = scaler.transform(X_test[num_cols])

    scaler_path = os.path.join(MODEL_DIR, "scaler.joblib")
    joblib.dump(scaler, scaler_path)
    print(f"  Scaler saved    : {scaler_path}")
    return X_train_sc, X_val_sc, X_test_sc


# ─── SMOTE RESAMPLING ─────────────────────────────────────────────────────────
def apply_smote(X_train, y_train):
    """
    Apply SMOTE to training set to balance class distribution.
    NOTE: SMOTE is applied AFTER splitting to prevent data leakage.
    """
    label_map   = {0: "Low", 1: "Moderate", 2: "High"}
    before      = pd.Series(y_train).value_counts().sort_index()

    smote       = SMOTE(random_state=SEED, k_neighbors=5)
    X_res, y_res = smote.fit_resample(X_train, y_train)

    after        = pd.Series(y_res).value_counts().sort_index()
    print(f"  SMOTE resampling:")
    for k in sorted(label_map):
        b = before.get(k, 0)
        a = after.get(k, 0)
        print(f"    {label_map[k]:10s}: {b:5,} → {a:5,}")
    return pd.DataFrame(X_res, columns=X_train.columns), pd.Series(y_res, name=TARGET_COL)


# ─── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("RESPIRATORY ML — Step 3: Preprocessing")
    print("=" * 60)

    report_lines = ["PREPROCESSING REPORT", "=" * 50, ""]

    # 1. Load
    print("\n[1/6] Loading data...")
    df = load_data()
    report_lines.append(f"Raw data shape       : {df.shape}")

    # 2. Impute
    print("\n[2/6] Imputing missing values...")
    df = impute_missing(df)

    # 3. Outliers
    print("\n[3/6] Removing outliers...")
    df = remove_outliers(df)
    report_lines.append(f"After outlier removal: {df.shape}")

    # 4. Feature engineering
    print("\n[4/6] Engineering features...")
    df = engineer_features(df)
    feature_cols = get_feature_columns(df)
    print(f"  Feature columns : {len(feature_cols)}")
    report_lines.append(f"Feature columns      : {len(feature_cols)}")
    report_lines.append(f"Features             : {feature_cols}")

    # 5. Split
    print("\n[5/6] Splitting dataset...")
    X = df[feature_cols]
    y = df[TARGET_COL]
    X_train, X_val, X_test, y_train, y_val, y_test = split_data(X, y)

    # 6. Scale
    print("\n[6/6] Scaling and resampling...")
    X_train_sc, X_val_sc, X_test_sc = scale_features(X_train, X_val, X_test, feature_cols)
    X_train_res, y_train_res = apply_smote(X_train_sc, y_train)

    # ── Save splits
    splits = {
        "X_train": X_train_sc, "X_val": X_val_sc, "X_test": X_test_sc,
        "y_train": y_train,     "y_val": y_val,    "y_test": y_test,
        "X_train_res": X_train_res, "y_train_res": y_train_res,
    }
    for name, data in splits.items():
        path = os.path.join(PROC_DIR, f"{name}.csv")
        (data.to_frame() if isinstance(data, pd.Series) else data).to_csv(path, index=False)

    # Save feature names
    feat_path = os.path.join(MODEL_DIR, "feature_names.json")
    with open(feat_path, "w") as f:
        json.dump(feature_cols, f, indent=2)
    print(f"  Feature names   : {feat_path}")

    # Save report
    label_dist = pd.Series(y).value_counts(normalize=True).sort_index()
    report_lines += [
        "",
        "Class distribution (full dataset):",
        f"  Low      (0): {label_dist.get(0, 0)*100:.1f}%",
        f"  Moderate (1): {label_dist.get(1, 0)*100:.1f}%",
        f"  High     (2): {label_dist.get(2, 0)*100:.1f}%",
    ]
    report_path = os.path.join(OUTPUT_DIR, "preprocessing_report.txt")
    with open(report_path, "w") as f:
        f.write("\n".join(report_lines))

    print(f"\n  Report saved    : {report_path}")
    print("\nDone. Next step: python 04_train_evaluate.py")
