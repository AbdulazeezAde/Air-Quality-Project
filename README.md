# Respiratory Disease Risk Prediction — ML Pipeline

**Project:** Mobile Platform for Predicting Respiratory Diseases Based on Air Quality and Weather Conditions  
**Stack:** Python · XGBoost · scikit-learn · pandas · Flutter (Phase 2)

---

## Project Structure

```
respiratory_ml/
├── scripts/
│   ├── 01_data_collection.py     # Fetch real data from OpenAQ + OpenWeatherMap APIs
│   ├── 02_build_training_dataset.py # Build national modelled dataset (36 states + FCT)
│   ├── 03_preprocessing.py       # Imputation, outlier removal, scaling, SMOTE
│   ├── 04_train_evaluate.py      # Train LR, RF, XGBoost — evaluate + produce charts
│   └── build_notebook.py         # Builds the .ipynb notebook
├── data/
│   ├── raw_combined.csv          # Raw merged dataset
│   └── processed/                # Train/val/test splits + SMOTE-resampled train
├── models/
│   ├── best_model.joblib         # Selected model by F1 macro
│   ├── xgboost_model.joblib      # XGBoost compatibility model
│   ├── all_models.joblib         # All three fitted models
│   ├── scaler.joblib             # Fitted StandardScaler
│   └── feature_names.json        # Input feature names (for inference)
├── outputs/
│   ├── confusion_matrices_all.png
│   ├── roc_curves.png
│   ├── feature_importance.png
│   ├── model_comparison_table.png
│   ├── model_comparison.csv
│   ├── evaluation_report.txt
│   └── preprocessing_report.txt
└── README.md
```

## Quick Start

```bash
pip install pandas numpy scikit-learn xgboost imbalanced-learn matplotlib seaborn joblib jupyter

# Option A: Use packaged national training dataset
python scripts/02_build_training_dataset.py
python scripts/03_preprocessing.py
python scripts/04_train_evaluate.py

# Option B: Use real API data
# 1. Set OPENWEATHER_API_KEY in 01_data_collection.py
# 2. Run:
python scripts/01_data_collection.py
python scripts/03_preprocessing.py
python scripts/04_train_evaluate.py

# Option C: Run the React frontend
cd frontend
npm install
npm run dev
```

## FastAPI Inference API

Run a local REST API that loads the saved model artefacts from `models/`:

```bash
pip install fastapi uvicorn
uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

- Interactive docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`
- Supported cities: `http://127.0.0.1:8000/cities`
- Location prediction: `POST http://127.0.0.1:8000/predict/location`
- History: `http://127.0.0.1:8000/history`
- Stats: `http://127.0.0.1:8000/history/stats`

Example request (PowerShell):

```powershell
$body = @{ city = "Lagos" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/predict/location?model=best" -ContentType "application/json" -Body $body
```

## Data Sources and Modelling Basis
| Source | Data | Key Required |
|--------|------|-------------|
| [OpenAQ v2](https://api.openaq.org/v2/) | PM2.5, PM10, NO2, SO2, CO, O3 | No |
| [OpenWeatherMap](https://openweathermap.org/api) | Temp, Humidity, Wind | Yes (free tier) |
| WHO air-quality guidelines / EPA AQI breakpoints | Risk thresholds and AQI conversion | No |
| Nigerian urban pollution literature | State-capital profile assumptions for traffic, dust, industry and oil/gas activity | No |

## Input Features (21 total)
`pm25, pm10, no2, so2, co, o3, aqi, temp_c, humidity, wind_speed, pressure_hpa,`  
`poll_load_idx, temp_hum_idx, pm25_lag1, pm25_lag2, aqi_lag1,`  
`season_dry, month_sin, month_cos, city_enc, aqi_cat`

## Output Classes
| Label | Value | Meaning |
|-------|-------|---------|
| Low | 0 | Minimal respiratory risk |
| Moderate | 1 | Caution for sensitive groups |
| High | 2 | Significant risk — limit outdoor exposure |

## Results

| Model | Accuracy | F1 Macro | ROC-AUC |
|-------|----------|----------|---------|
| Logistic Regression | 74.21% | 0.6654 | 0.9216 |
| **Random Forest** | **81.07%** | **0.7146** | **0.9132** |
| XGBoost | 82.93% | 0.7084 | 0.9137 |


## Frontend

A React/Vite frontend is available in `frontend/`. It uses the dataset-backed backend endpoints and does not expose the raw manual feature-vector prediction form.

```bash
cd frontend
npm install
npm run dev
```

Default frontend URL: `http://127.0.0.1:5173`

If the backend is not running on `http://127.0.0.1:8000`, set `VITE_API_BASE_URL` in `frontend/.env`.
