# Project Architecture

## 1. Purpose and current scope

This repository is a local, file-based forecasting prototype for daily peak electricity demand in Delhi, India. It uses historical demand and weather observations to train and evaluate regression models, produce a one-calendar-day-ahead demand estimate, assign a demand-risk category, and present stored data through a Flask API and browser dashboard.

The implemented product is a forecasting and analytics system. Its “optimization” language refers to planning recommendations: it does not optimize dispatch, control equipment, issue grid instructions, or guarantee energy savings. The current data and saved forecast are historical artifacts; the application does not retrieve live demand or weather.

## 2. System context

```mermaid
flowchart LR
    Raw[Raw Delhi demand and weather CSV] --> Audit[Dataset inspection and audit scripts]
    Raw --> Clean[Cleaning and validation]
    Clean --> CleanCSV[cleaned_daily_data.csv]
    CleanCSV --> EDA[Exploratory analytics]
    EDA --> Reports[CSV reports and figures]
    CleanCSV --> Features[Time-series feature engineering]
    Features --> FeatureCSV[feature_dataset.csv]
    FeatureCSV --> Experiments[Chronological model experiments and tuning]
    Experiments --> Eval[Metrics, predictions, diagnostics]
    FeatureCSV --> Production[Production Ridge training]
    Production --> Model[Model, feature schema, metadata]
    CleanCSV --> Forecast[Next-day feature construction and prediction]
    Model --> Forecast
    Forecast --> ForecastCSV[next_day_forecast.csv]
    FeatureCSV --> Risk[Training-partition demand thresholds]
    ForecastCSV --> Risk
    Risk --> RiskCSV[demand_risk_advisory.csv]
    CleanCSV --> API[Flask API]
    ForecastCSV --> API
    RiskCSV --> API
    Reports --> API
    API --> Browser[HTML, CSS and JavaScript dashboard]
```

The data-science and serving layers communicate through files rather than a database or in-memory service. Training and forecast scripts write CSV and Joblib/JSON artifacts. The Flask process reads those artifacts when routes are called; it does not load the production model or calculate a new forecast during a request.

## 3. Repository components

| Area | Responsibility |
|---|---|
| `data/raw/` | Source dataset and its description. `df_final.csv` is the daily Delhi demand/weather input. |
| `src/data/` | Dataset inspection, raw-data investigation, cleaning, and audit artifact generation. |
| `src/features/` | Calendar reindexing and leakage-aware lag, rolling, and calendar feature generation. |
| `src/models/` | Baselines, linear and tree/MLP experiments, tuning, evaluation, production training, model verification, and forecast generation. |
| `src/analytics/` | EDA report generation, demand-risk advisory generation, and additional analysis helpers. |
| `src/utils/config.py` | Resolves the project root and common data/model/output paths and defines the date and target column names. |
| `models/` | Serialized candidate and production models plus production feature schema and metadata. |
| `outputs/` | Audit reports, charts, model evaluation reports, test predictions, forecast, and risk advisory. |
| `api/app.py` | Flask application, JSON routes, CSV readers, dashboard serving, and recommendation calculations. |
| `app/templates/`, `app/static/` | Dashboard HTML, CSS, JavaScript, and image assets. |
| `tests/` | Unit-test modules for data and model behavior. |
| `docs/implementationpan.md` | Project goals, data contract, planned workflow, known limitations, and backlog. |

`run.py` and `app/dashboard.py` are empty. The actual web application is `api/app.py`; there is no implemented top-level pipeline runner or command-line orchestrator.

### Data and audit scripts

- `src/data/inspect_dataset.py` profiles raw columns, types, missingness, and date/demand properties.
- `src/data/investigate_data.py` investigates zero demand and date consistency and writes supporting reports.
- `src/data/preprocess.py` validates the required `DATE` and `POWER_DEMAND` columns, coerces their types, excludes invalid/non-positive demand records, removes selected source metadata columns, sorts by date, and writes the cleaned dataset plus exclusion reports.
- `src/features/feature_engineering.py` turns cleaned observations into the supervised feature table.
- `src/analytics/eda.py` writes descriptive demand/weather tables and figures from cleaned data.

### Model scripts

- `src/models/linear_models.py` compares linear regression, Ridge, and demand baselines with chronological holdout and time-series cross-validation.
- `src/models/train.py` trains/tunes advanced ensemble candidates using an 80/20 chronological split and time-series folds.
- `src/models/tune.py` runs additional hyperparameter searches for Random Forest and MLP candidates.
- `src/models/evaluate.py` produces evaluation diagnostics and feature/error reports for saved models.
- `src/models/final_validation.py` contains final model validation/reporting logic.
- `src/models/train_production.py` fits the production Ridge pipeline on the complete engineered dataset and saves model, feature-list, and metadata artifacts.
- `src/models/verify_production.py` checks the saved production artifacts.
- `src/models/forecast.py` builds features for the day after the last cleaned date, loads the production artifacts, predicts, and writes the forecast CSV.

### Analytics and advisory code

- `src/analytics/risk_advisor.py` assigns Normal, High, or Critical risk from historical demand quantiles and writes a risk-advisory CSV.
- `src/analytics/peak_detection.py` and `src/analytics/recommendations.py` contain additional analytics helpers. The served `/api/advisory/recommendations` response is built in `api/app.py` and derives recommendations from the cleaned data and saved forecast/risk files.
- `api/app.py` also calculates dashboard summary, historical demand, weather analytics, and model-insight responses from CSV artifacts.

## 4. Data contracts and transformations

### Raw input

The source is `data/raw/df_final.csv`; `data/raw/power.txt` describes the dataset. Its required fields are:

- `DATE`: observation date.
- `POWER_DEMAND`: daily peak demand, in MW.

The input also includes weather observations such as temperature, humidity, precipitation, wind speed, and solar radiation, as well as source metadata. The available source describes 870 observations from 2022-05-01 through 2024-09-18.

### Cleaned data

`data/processed/cleaned_daily_data.csv` is the shared input for analysis and forecasting. The checked-in cleaning report records 857 retained observations after excluding 13 zero-demand rows; it records no invalid dates/demand or negative demand. The raw audit also reports two missing calendar dates. Those dates are not synthesized, and the raw source is not modified.

The cleaning script preserves removed invalid and zero-demand rows under `outputs/` and writes a text report. It removes selected columns including `preciptype`, source name/timestamp fields, sunrise/sunset, descriptions, and station identifiers. It does not implement a broad weather-imputation policy.

### Supervised feature data

`data/processed/feature_dataset.csv` has one row for each eligible observed target date. The feature builder creates a complete calendar index internally, leaves absent demand/weather values missing, then drops rows without a target or all required features. The checked-in feature report records 676 supervised rows, 28 model features, and a target-date span from 2022-05-15 through 2024-09-18.

The production feature schema consists of:

- Demand lags at 1, 2, 3, 7, and 14 days.
- Shifted 7- and 14-day demand means and shifted 7-day standard deviation.
- Month, weekday, day-of-year, weekend indicator, and cyclical encodings for month, weekday, and day of year.
- Previous-day and three-day historical rolling means for temperature, humidity, precipitation, wind speed, and solar radiation.

Demand and weather rolling features shift by one day before aggregation. Thus, the training row for a target date is intended to use historical observations only; target-day weather is unavailable to, and not included in, this feature schema.

## 5. Model training and forecast path

The experiment scripts sort data chronologically, reserve the last 20% for holdout evaluation, and use `TimeSeriesSplit` for cross-validation on training history. Model outputs include CSV metric tables, fold results, predictions, and serialized experimental models. These are experiment artifacts, distinct from the promoted production model.

The saved production artifact metadata identifies:

- Model: Ridge Regression, `alpha=0.1`.
- Preprocessing: `StandardScaler` in a scikit-learn pipeline.
- Target: `POWER_DEMAND` in MW.
- Training rows/features: 676 rows and 28 features.
- Training date range: 2022-05-15 through 2024-09-18.

The production trainer fits on all available feature rows after experiments. Its saved artifacts are `models/production_model.joblib`, `models/production_features.json`, and `models/production_metadata.json`. The model is trained on all history; the metadata itself does not represent a new independent performance evaluation.

For forecasting, `src/models/forecast.py` reads the cleaned dataset, sets the forecast date to the latest observed date plus one calendar day, constructs demand/weather history features and calendar features, checks required feature names and missing values, loads the model/schema, predicts, rejects a non-positive prediction, then writes `outputs/predictions/next_day_forecast.csv`. No target-day weather forecast is retrieved or used.

### Risk classification

`src/analytics/risk_advisor.py` computes the 90th and 95th percentile thresholds from the first 80% of chronologically sorted feature rows, then compares the stored forecast with those thresholds:

- Below the 90th percentile: Normal.
- At or above the 90th percentile and below the 95th: High.
- At or above the 95th percentile: Critical.

It writes threshold values, margins, risk level/category, and advisory text to `outputs/predictions/demand_risk_advisory.csv`. This is a statistical heuristic, not an operational capacity limit.

## 6. Serving and dashboard architecture

`api/app.py` creates a Flask application configured to serve `app/templates/index.html` and assets from `app/static/`. The browser code calls same-origin JSON endpoints, renders charts and cards, and supports navigation among overview, forecast, historical, weather, risk, advisory, and model-insights sections.

| Endpoint | Reads or computes | Response purpose |
|---|---|---|
| `GET /` | HTML template | Serves the dashboard shell. |
| `GET /api/health` | No project artifact | Basic process health response. |
| `GET /api/dashboard/summary` | Cleaned daily CSV | Record count, date range, and demand summary values. |
| `GET /api/dashboard/demand-history` | Cleaned daily CSV; optional `start` and `end` date filters | Historical demand series. Invalid date filters return HTTP 400. |
| `GET /api/forecast/latest` | `next_day_forecast.csv` | Latest stored forecast fields. |
| `GET /api/risk/latest` | `demand_risk_advisory.csv` | Latest stored risk thresholds/category/advisory. |
| `GET /api/weather/analytics` | Cleaned daily CSV | Weather statistics, relationships, and demand correlations. |
| `GET /api/advisory/recommendations` | Cleaned data plus saved forecast and risk files | Rule-based planning recommendations and disclaimer. |
| `GET /api/model/insights` | Model comparison/CV CSVs and linear test predictions | Selected-model metrics, experiment comparisons, CV values, and actual-vs-predicted records. |

Routes generally return JSON and translate missing files to 404 for forecast/risk/recommendation/model-artifact reads, with other errors returned as 500. The health route confirms that Flask responds; it does not verify artifact freshness or model readiness.

## 7. Artifact map

| Artifact | Producer | Consumer |
|---|---|---|
| `data/processed/cleaned_daily_data.csv` | `src/data/preprocess.py` | EDA, feature generation, forecast generation, Flask summary/history/weather/recommendations. |
| `data/processed/feature_dataset.csv` | `src/features/feature_engineering.py` | Model experiments, production training, risk threshold calculation. |
| `models/production_model.joblib` | `src/models/train_production.py` | `src/models/forecast.py`. |
| `models/production_features.json` | `src/models/train_production.py` | Forecast feature selection and ordering. |
| `models/production_metadata.json` | `src/models/train_production.py` | Human-readable production model metadata/verification. |
| `outputs/reports/*.csv` and `outputs/figures/*.png` | Data, EDA, and model scripts | Model-insights API and human analysis. |
| `outputs/predictions/next_day_forecast.csv` | `src/models/forecast.py` | Risk advisor, forecast API, recommendations API, dashboard. |
| `outputs/predictions/demand_risk_advisory.csv` | `src/analytics/risk_advisor.py` | Risk API, recommendations API, dashboard. |

Other `outputs/predictions/` CSVs are historical holdout or diagnostic predictions, not necessarily current operational forecasts. Model files such as `best_model.joblib`, `best_ml_model.joblib`, and tuned/linear candidate artifacts belong to experiments unless explicitly selected by a script.

## 8. Local execution model

There is no orchestration command implemented in `run.py`. Individual modules have executable entry points and are intended to be invoked from the repository root. A normal rebuild order is:

```powershell
python -m src.data.inspect_dataset
python -m src.data.investigate_data
python -m src.data.preprocess
python -m src.features.feature_engineering
python -m src.analytics.eda
```

Run model experiments separately as needed:

```powershell
python -m src.models.linear_models
python -m src.models.train
python -m src.models.tune
python -m src.models.evaluate
```

To refresh production artifacts and the saved forecast/risk files:

```powershell
python -m src.models.train_production
python -m src.models.verify_production
python -m src.models.forecast
python -m src.analytics.risk_advisor
```

Start the local Flask development server from the repository root with:

```powershell
python -m api.app
```

The app binds to `127.0.0.1:5000` and currently enables Flask debug mode. These commands describe the existing module entry points; they are not a transactional end-to-end pipeline. Each script reads and writes shared fixed paths, and later stages can consume stale artifacts if earlier stages were skipped.

## 9. Configuration and dependencies

`src/utils/config.py` derives `BASE_DIR` from its own path, then defines raw, processed, model, and output directories plus `DATE` and `POWER_DEMAND` names. It creates some output directories at import time. The Flask module defines its own project and artifact paths. There is no environment-specific configuration layer for paths, host, or port.

The listed runtime stack is Python with pandas, NumPy, scikit-learn, Joblib, Flask, Matplotlib, Seaborn, Plotly, Streamlit, pytest, and Jupyter packages. `requirements.txt` lists package names without version pins. Flask serves the dashboard; Streamlit is listed as a dependency but is not the active UI in the repository structure.

## 10. Operational limits and architecture backlog

- **Data freshness:** Checked-in data ends 2024-09-18; the checked-in next-day forecast is dated 2024-09-19. No freshness gate prevents stale forecast files from being served.
- **No automated ingestion:** There is no live demand/weather provider, scheduled refresh, or upload workflow.
- **File-based coupling:** CSV schemas and fixed paths connect scripts and API. There is no database, artifact registry, versioned run directory, or source checksum.
- **Manual orchestration:** The user must run stages in the right order. `run.py` is empty, so rebuilding one artifact does not automatically refresh dependent artifacts.
- **Model monitoring:** No production drift/error monitoring, alerting, rollback, or automated promotion gate is implemented.
- **Serving hardening:** The app uses Flask's development server/debug mode, has no authentication, and does not configure a production WSGI server. Error responses may expose exception text.
- **Model limitations:** Weather inputs are historical lags/rolling windows, not forecast weather; forecast horizon is fixed at one day. Thresholds are quantiles from the historical training portion, not grid operating limits. Performance can change as demand patterns evolve.
- **Testing and delivery:** Test modules exist, but this architecture review did not execute them. No CI or deployment/container configuration is present in the repository file list. The README is empty, so setup and user-facing instructions still need a home.

These constraints matter when treating the dashboard as an operational tool: the current implementation is suitable for local analysis and demonstration with its supplied artifacts, not a live grid operations service.
