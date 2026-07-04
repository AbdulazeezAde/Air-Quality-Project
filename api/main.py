from __future__ import annotations

import json
import math
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, create_model


REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
MODELS_DIR = REPO_ROOT / "models"
DATASET_PATH = DATA_DIR / "training_dataset.csv"
HISTORY_DB = DATA_DIR / "prediction_history.db"

LABELS: dict[int, str] = {0: "Low", 1: "Moderate", 2: "High"}
NUMERIC_DATASET_COLS = [
    "pm25", "pm10", "no2", "so2", "co", "o3", "aqi", "temp_c", "humidity",
    "wind_speed", "pressure_hpa", "poll_load_idx", "temp_hum_idx", "pm25_lag1",
    "pm25_lag2", "aqi_lag1",
]
READING_COLS = [
    "pm25", "pm10", "no2", "so2", "co", "o3", "aqi", "temp_c", "humidity",
    "wind_speed", "pressure_hpa",
]


def _load_feature_names() -> list[str]:
    path = MODELS_DIR / "feature_names.json"
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path}. Run preprocessing/training to generate model artefacts."
        )
    feature_names = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(feature_names, list) or not all(isinstance(x, str) for x in feature_names):
        raise ValueError(f"Invalid feature list in {path}")
    return feature_names


def _load_dataset() -> pd.DataFrame:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Missing {DATASET_PATH}. Run scripts/02_build_training_dataset.py first.")
    df = pd.read_csv(DATASET_PATH, parse_dates=["date"])
    required = {"state", "city", "geopolitical_zone", "lat", "lon", "date", "month", "season", *NUMERIC_DATASET_COLS}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")
    df = df.sort_values(["state", "city", "date"]).reset_index(drop=True)
    for col in NUMERIC_DATASET_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df.groupby(["state", "city"], group_keys=False)[col].apply(
            lambda s: s.ffill().bfill().fillna(s.median())
        )
        df[col] = df[col].fillna(df[col].median())
    return df


FEATURE_NAMES = _load_feature_names()
DATASET = _load_dataset()
STATE_MAP = {name: i for i, name in enumerate(sorted(DATASET["state"].unique()))}
CITY_MAP = {name: i for i, name in enumerate(sorted(DATASET["city"].unique()))}
ZONE_VALUES = sorted(DATASET["geopolitical_zone"].unique())

# Pydantic model that enforces the exact feature set (no missing/extras).
FeatureVector = create_model(
    "FeatureVector",
    __config__=ConfigDict(extra="forbid"),
    **{name: (float, ...) for name in FEATURE_NAMES},
)


class PredictionOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: int
    class_name: str
    probabilities: dict[str, float] | None = None


class PredictResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    prediction: PredictionOut


class PredictBatchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    predictions: list[PredictionOut]


class LocationPredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    city: str | None = None


class CityOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    state: str
    lat: float
    lon: float
    city_enc: int
    state_enc: int
    region: str
    latest_date: str
    records: int
    avg_pm25: float
    avg_aqi: float


class LocationPredictionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prediction_id: int
    timestamp: str
    model: str
    city: str
    state: str
    region: str
    latitude: float
    longitude: float
    distance_km: float | None
    risk_label: int
    risk_name: str
    probabilities: dict[str, float] | None = None
    aqi: float
    pm25: float
    pm10: float
    no2: float
    so2: float
    co: float
    o3: float
    temperature: float
    humidity: float
    wind_speed: float
    pressure_hpa: float
    reading_date: str
    data_source: str
    external_api_status: str


class HistoryEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    timestamp: str
    city: str
    state: str
    region: str
    model: str
    risk_label: int
    risk_name: str
    aqi: float
    pm25: float
    pm10: float
    temperature: float
    humidity: float
    wind_speed: float
    data_source: str
    external_api_status: str


class HistoryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    entries: list[HistoryEntry]


class StatsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    days: int
    total_predictions: int
    risk_distribution: dict[str, int]
    most_active_city: str | None
    average_readings: dict[str, float | None]


def _load_models() -> dict[str, Any]:
    registry: dict[str, Any] = {}

    best_path = MODELS_DIR / "best_model.joblib"
    if best_path.exists():
        registry["best"] = joblib.load(best_path)

    xgb_path = MODELS_DIR / "xgboost_model.joblib"
    if xgb_path.exists():
        registry["xgboost"] = joblib.load(xgb_path)

    all_path = MODELS_DIR / "all_models.joblib"
    if all_path.exists():
        all_models = joblib.load(all_path)
        if isinstance(all_models, dict):
            if "Logistic Regression" in all_models:
                registry["logistic_regression"] = all_models["Logistic Regression"]
            if "Random Forest" in all_models:
                registry["random_forest"] = all_models["Random Forest"]
            if "XGBoost" in all_models and "xgboost" not in registry:
                registry["xgboost"] = all_models["XGBoost"]

    if not registry:
        raise FileNotFoundError(
            f"No models found in {MODELS_DIR}. Expected best_model.joblib, xgboost_model.joblib, or all_models.joblib."
        )

    return registry


def _load_scaler() -> Any:
    path = MODELS_DIR / "scaler.joblib"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run preprocessing to generate model artefacts.")
    return joblib.load(path)


SCALER = _load_scaler()
MODELS = _load_models()


def _init_history_db() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS prediction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                city TEXT NOT NULL,
                state TEXT NOT NULL,
                region TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                distance_km REAL,
                model TEXT NOT NULL,
                risk_label INTEGER NOT NULL,
                risk_name TEXT NOT NULL,
                pm25 REAL NOT NULL,
                pm10 REAL NOT NULL,
                no2 REAL NOT NULL,
                so2 REAL NOT NULL,
                co REAL NOT NULL,
                o3 REAL NOT NULL,
                aqi REAL NOT NULL,
                temp_c REAL NOT NULL,
                humidity REAL NOT NULL,
                wind_speed REAL NOT NULL,
                pressure_hpa REAL NOT NULL,
                reading_date TEXT NOT NULL,
                data_source TEXT NOT NULL,
                external_api_status TEXT NOT NULL,
                probabilities_json TEXT
            )
            """
        )


def _connect_history() -> sqlite3.Connection:
    conn = sqlite3.connect(HISTORY_DB)
    conn.row_factory = sqlite3.Row
    return conn


_init_history_db()


def _to_df(items: list[FeatureVector]) -> pd.DataFrame:
    rows = [item.model_dump() for item in items]
    df = pd.DataFrame.from_records(rows, columns=FEATURE_NAMES)
    return df.astype(float)


def _scale(df: pd.DataFrame) -> pd.DataFrame:
    expected = list(getattr(SCALER, "feature_names_in_", FEATURE_NAMES))
    if expected != FEATURE_NAMES:
        raise RuntimeError(
            "Feature order mismatch between scaler and feature_names.json. "
            "Re-run preprocessing and training to regenerate consistent artefacts."
        )

    arr = SCALER.transform(df[FEATURE_NAMES])
    return pd.DataFrame(arr, columns=FEATURE_NAMES)


def _predict(model_key: str, X: pd.DataFrame, *, return_proba: bool) -> list[PredictionOut]:
    if model_key not in MODELS:
        raise HTTPException(
            status_code=400,
            detail={"error": "unknown_model", "available_models": sorted(MODELS.keys())},
        )

    model = MODELS[model_key]
    pred = np.asarray(model.predict(X)).astype(int).tolist()

    probas: np.ndarray | None = None
    classes: list[Any] | None = None
    if return_proba:
        if not hasattr(model, "predict_proba"):
            raise HTTPException(
                status_code=400,
                detail={"error": "predict_proba_unavailable", "model": model_key},
            )
        probas = np.asarray(model.predict_proba(X), dtype=float)
        classes_attr = getattr(model, "classes_", None)
        if classes_attr is not None:
            classes = list(np.asarray(classes_attr).tolist())

    out: list[PredictionOut] = []
    for i, label in enumerate(pred):
        class_name = LABELS.get(label, str(label))
        probs: dict[str, float] | None = None
        if probas is not None:
            if classes is None:
                classes = list(range(probas.shape[1]))
            probs = {}
            for j, cls in enumerate(classes):
                cls_int = int(cls) if isinstance(cls, (int, np.integer, float, np.floating)) else cls
                cls_name = LABELS.get(cls_int, str(cls_int))
                probs[cls_name] = float(probas[i, j])
        out.append(PredictionOut(label=label, class_name=class_name, probabilities=probs))
    return out


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _city_summary_df() -> pd.DataFrame:
    grouped = DATASET.groupby(["state", "city", "geopolitical_zone"], as_index=False)
    latest = grouped.tail(1)[["state", "city", "geopolitical_zone", "lat", "lon", "date"]]
    stats = grouped.agg(records=("date", "size"), avg_pm25=("pm25", "mean"), avg_aqi=("aqi", "mean"))
    merged = latest.merge(stats, on=["state", "city", "geopolitical_zone"], how="left")
    return merged.sort_values(["state", "city"]).reset_index(drop=True)


def _city_to_out(row: pd.Series) -> CityOut:
    return CityOut(
        name=str(row["city"]),
        state=str(row["state"]),
        lat=float(row["lat"]),
        lon=float(row["lon"]),
        city_enc=int(CITY_MAP[str(row["city"])]),
        state_enc=int(STATE_MAP[str(row["state"])]),
        region=str(row["geopolitical_zone"]),
        latest_date=pd.Timestamp(row["date"]).date().isoformat(),
        records=int(row["records"]),
        avg_pm25=round(float(row["avg_pm25"]), 2),
        avg_aqi=round(float(row["avg_aqi"]), 2),
    )


def _find_city(city: str) -> pd.Series | None:
    needle = city.strip().casefold()
    city_df = _city_summary_df()
    exact = city_df[city_df["city"].str.casefold() == needle]
    if exact.empty:
        exact = city_df[city_df["state"].str.casefold() == needle]
    if exact.empty:
        contains = city_df[city_df["city"].str.casefold().str.contains(needle, regex=False)]
        exact = contains if not contains.empty else exact
    if exact.empty:
        return None
    return exact.iloc[0]


def _resolve_location(payload: LocationPredictionRequest) -> tuple[pd.Series, float | None]:
    if payload.city:
        found = _find_city(payload.city)
        if found is None:
            raise HTTPException(status_code=404, detail={"error": "unsupported_city", "city": payload.city})
        distance = None
        if payload.latitude is not None and payload.longitude is not None:
            distance = _haversine_km(payload.latitude, payload.longitude, float(found["lat"]), float(found["lon"]))
        return found, distance

    if payload.latitude is None or payload.longitude is None:
        raise HTTPException(status_code=400, detail={"error": "latitude_longitude_or_city_required"})

    city_df = _city_summary_df().copy()
    city_df["distance_km"] = city_df.apply(
        lambda row: _haversine_km(payload.latitude, payload.longitude, float(row["lat"]), float(row["lon"])),
        axis=1,
    )
    nearest = city_df.sort_values("distance_km").iloc[0]
    return nearest, float(nearest["distance_km"])


def _latest_city_reading(state: str, city: str) -> pd.Series:
    rows = DATASET[(DATASET["state"] == state) & (DATASET["city"] == city)].sort_values("date")
    if rows.empty:
        raise HTTPException(status_code=404, detail={"error": "city_reading_not_found", "city": city, "state": state})
    return rows.iloc[-1]


def _aqi_category(aqi: float) -> float:
    if aqi <= 50:
        return 0.0
    if aqi <= 100:
        return 1.0
    if aqi <= 150:
        return 2.0
    if aqi <= 200:
        return 3.0
    if aqi <= 300:
        return 4.0
    return 5.0


def _features_from_reading(row: pd.Series) -> pd.DataFrame:
    values: dict[str, float] = {}
    for col in FEATURE_NAMES:
        if col in row.index:
            values[col] = float(row[col])
        elif col == "season_dry":
            values[col] = 1.0 if str(row["season"]).lower() == "dry" else 0.0
        elif col == "month_sin":
            values[col] = float(np.sin(2 * np.pi * int(row["month"]) / 12))
        elif col == "month_cos":
            values[col] = float(np.cos(2 * np.pi * int(row["month"]) / 12))
        elif col == "state_enc":
            values[col] = float(STATE_MAP[str(row["state"])])
        elif col == "city_enc":
            values[col] = float(CITY_MAP[str(row["city"])])
        elif col.startswith("zone_"):
            values[col] = 1.0 if col == f"zone_{row['geopolitical_zone']}" else 0.0
        elif col == "aqi_cat":
            values[col] = _aqi_category(float(row["aqi"]))
        else:
            raise RuntimeError(f"Cannot derive feature {col!r} from dataset row")
    return pd.DataFrame([values], columns=FEATURE_NAMES)


def _insert_history(
    *,
    row: pd.Series,
    model: str,
    pred: PredictionOut,
    distance_km: float | None,
    data_source: str,
    external_api_status: str,
) -> int:
    timestamp = datetime.now(timezone.utc).isoformat()
    probabilities_json = json.dumps(pred.probabilities) if pred.probabilities is not None else None
    with _connect_history() as conn:
        cur = conn.execute(
            """
            INSERT INTO prediction_history (
                timestamp, city, state, region, lat, lon, distance_km, model, risk_label, risk_name,
                pm25, pm10, no2, so2, co, o3, aqi, temp_c, humidity, wind_speed, pressure_hpa,
                reading_date, data_source, external_api_status, probabilities_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                str(row["city"]),
                str(row["state"]),
                str(row["geopolitical_zone"]),
                float(row["lat"]),
                float(row["lon"]),
                distance_km,
                model,
                pred.label,
                pred.class_name,
                float(row["pm25"]),
                float(row["pm10"]),
                float(row["no2"]),
                float(row["so2"]),
                float(row["co"]),
                float(row["o3"]),
                float(row["aqi"]),
                float(row["temp_c"]),
                float(row["humidity"]),
                float(row["wind_speed"]),
                float(row["pressure_hpa"]),
                pd.Timestamp(row["date"]).date().isoformat(),
                data_source,
                external_api_status,
                probabilities_json,
            ),
        )
        return int(cur.lastrowid)


def _history_row_to_entry(row: sqlite3.Row) -> HistoryEntry:
    return HistoryEntry(
        id=int(row["id"]),
        timestamp=str(row["timestamp"]),
        city=str(row["city"]),
        state=str(row["state"]),
        region=str(row["region"]),
        model=str(row["model"]),
        risk_label=int(row["risk_label"]),
        risk_name=str(row["risk_name"]),
        aqi=float(row["aqi"]),
        pm25=float(row["pm25"]),
        pm10=float(row["pm10"]),
        temperature=float(row["temp_c"]),
        humidity=float(row["humidity"]),
        wind_speed=float(row["wind_speed"]),
        data_source=str(row["data_source"]),
        external_api_status=str(row["external_api_status"]),
    )


def _response_from_history_id(prediction_id: int, probabilities: dict[str, float] | None = None) -> LocationPredictionResponse:
    with _connect_history() as conn:
        row = conn.execute("SELECT * FROM prediction_history WHERE id = ?", (prediction_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail={"error": "prediction_not_found", "id": prediction_id})
    if probabilities is None and row["probabilities_json"]:
        probabilities = json.loads(row["probabilities_json"])
    return LocationPredictionResponse(
        prediction_id=int(row["id"]),
        timestamp=str(row["timestamp"]),
        model=str(row["model"]),
        city=str(row["city"]),
        state=str(row["state"]),
        region=str(row["region"]),
        latitude=float(row["lat"]),
        longitude=float(row["lon"]),
        distance_km=float(row["distance_km"]) if row["distance_km"] is not None else None,
        risk_label=int(row["risk_label"]),
        risk_name=str(row["risk_name"]),
        probabilities=probabilities,
        aqi=float(row["aqi"]),
        pm25=float(row["pm25"]),
        pm10=float(row["pm10"]),
        no2=float(row["no2"]),
        so2=float(row["so2"]),
        co=float(row["co"]),
        o3=float(row["o3"]),
        temperature=float(row["temp_c"]),
        humidity=float(row["humidity"]),
        wind_speed=float(row["wind_speed"]),
        pressure_hpa=float(row["pressure_hpa"]),
        reading_date=str(row["reading_date"]),
        data_source=str(row["data_source"]),
        external_api_status=str(row["external_api_status"]),
    )


app = FastAPI(
    title="Respiratory Risk Prediction API",
    version="1.1.0",
    description="FastAPI inference service for respiratory risk predictions using the national project dataset.",
)

_cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in _cors_origins if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "models_loaded": sorted(MODELS.keys()),
        "n_features": len(FEATURE_NAMES),
        "dataset_rows": int(len(DATASET)),
        "supported_cities": int(DATASET[["state", "city"]].drop_duplicates().shape[0]),
    }


@app.get("/metadata")
def metadata() -> dict[str, Any]:
    return {
        "feature_names": FEATURE_NAMES,
        "classes": [{"label": k, "name": v} for k, v in LABELS.items()],
        "models": sorted(MODELS.keys()),
        "dataset": str(DATASET_PATH.relative_to(REPO_ROOT)),
        "states": sorted(DATASET["state"].unique().tolist()),
        "regions": ZONE_VALUES,
    }


@app.get("/cities")
def list_cities() -> dict[str, Any]:
    cities = [_city_to_out(row) for _, row in _city_summary_df().iterrows()]
    return {"total": len(cities), "cities": cities}


@app.post("/predict", response_model=PredictResponse)
def predict(
    payload: FeatureVector,
    model: Literal["best", "xgboost", "random_forest", "logistic_regression"] = Query(default="best"),
    return_proba: bool = Query(default=True),
) -> PredictResponse:
    df = _to_df([payload])
    X = _scale(df)
    pred = _predict(model, X, return_proba=return_proba)[0]
    return PredictResponse(model=model, prediction=pred)


@app.post("/predict-batch", response_model=PredictBatchResponse)
def predict_batch(
    payload: list[FeatureVector],
    model: Literal["best", "xgboost", "random_forest", "logistic_regression"] = Query(default="best"),
    return_proba: bool = Query(default=True),
) -> PredictBatchResponse:
    if not payload:
        raise HTTPException(status_code=400, detail={"error": "empty_batch"})
    df = _to_df(payload)
    X = _scale(df)
    preds = _predict(model, X, return_proba=return_proba)
    return PredictBatchResponse(model=model, predictions=preds)


@app.post("/predict/location", response_model=LocationPredictionResponse)
def predict_location(
    payload: LocationPredictionRequest,
    model: Literal["best", "xgboost", "random_forest", "logistic_regression"] = Query(default="best"),
    return_proba: bool = Query(default=True),
) -> LocationPredictionResponse:
    city_row, distance_km = _resolve_location(payload)
    reading = _latest_city_reading(str(city_row["state"]), str(city_row["city"]))
    X = _scale(_features_from_reading(reading))
    pred = _predict(model, X, return_proba=return_proba)[0]
    prediction_id = _insert_history(
        row=reading,
        model=model,
        pred=pred,
        distance_km=distance_km,
        data_source="local_dataset",
        external_api_status="not_used",
    )
    return _response_from_history_id(prediction_id, pred.probabilities)


@app.get("/predict/{prediction_id}", response_model=LocationPredictionResponse)
def get_prediction(prediction_id: int) -> LocationPredictionResponse:
    return _response_from_history_id(prediction_id)


@app.get("/history", response_model=HistoryResponse)
def get_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
    days: int | None = Query(default=None, ge=1),
    risk_level: int | None = Query(default=None, ge=0, le=2),
) -> HistoryResponse:
    where: list[str] = []
    params: list[Any] = []
    if days is not None:
        where.append("timestamp >= datetime('now', ?)")
        params.append(f"-{days} days")
    if risk_level is not None:
        where.append("risk_label = ?")
        params.append(risk_level)
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    with _connect_history() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM prediction_history {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM prediction_history {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, limit, skip],
        ).fetchall()
    return HistoryResponse(total=int(total), entries=[_history_row_to_entry(row) for row in rows])


@app.get("/history/city/{city}", response_model=HistoryResponse)
def get_history_by_city(
    city: str,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
) -> HistoryResponse:
    with _connect_history() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM prediction_history WHERE lower(city) = lower(?) OR lower(state) = lower(?)",
            (city, city),
        ).fetchone()[0]
        rows = conn.execute(
            """
            SELECT * FROM prediction_history
            WHERE lower(city) = lower(?) OR lower(state) = lower(?)
            ORDER BY id DESC LIMIT ? OFFSET ?
            """,
            (city, city, limit, skip),
        ).fetchall()
    return HistoryResponse(total=int(total), entries=[_history_row_to_entry(row) for row in rows])


@app.get("/history/stats", response_model=StatsResponse)
def get_stats(days: int = Query(default=30, ge=1)) -> StatsResponse:
    with _connect_history() as conn:
        rows = conn.execute(
            "SELECT * FROM prediction_history WHERE timestamp >= datetime('now', ?) ORDER BY id DESC",
            (f"-{days} days",),
        ).fetchall()
    if not rows:
        return StatsResponse(
            days=days,
            total_predictions=0,
            risk_distribution={"Low": 0, "Moderate": 0, "High": 0},
            most_active_city=None,
            average_readings={"aqi": None, "pm25": None, "temperature": None},
        )
    df = pd.DataFrame([dict(row) for row in rows])
    risk_distribution = {name: int((df["risk_name"] == name).sum()) for name in LABELS.values()}
    most_active_city = str(df["city"].value_counts().idxmax())
    return StatsResponse(
        days=days,
        total_predictions=int(len(df)),
        risk_distribution=risk_distribution,
        most_active_city=most_active_city,
        average_readings={
            "aqi": round(float(df["aqi"].mean()), 2),
            "pm25": round(float(df["pm25"].mean()), 2),
            "temperature": round(float(df["temp_c"].mean()), 2),
        },
    )


@app.delete("/history/{prediction_id}")
def delete_history(prediction_id: int) -> dict[str, Any]:
    with _connect_history() as conn:
        cur = conn.execute("DELETE FROM prediction_history WHERE id = ?", (prediction_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail={"error": "prediction_not_found", "id": prediction_id})
    return {"deleted": True, "id": prediction_id}
