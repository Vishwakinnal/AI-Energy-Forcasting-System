# AI Smart Energy Forecasting

A local forecasting and analytics prototype for daily peak electricity demand in Delhi, India. The project combines historical demand and weather data, time-series feature engineering, regression model experiments, a one-day-ahead forecast, heuristic demand-risk labels, and a Flask dashboard/API.

> **Data freshness:** The supplied dataset ends on **2024-09-18**. The checked-in forecast is for **2024-09-19**. The application does not retrieve live demand or weather and does not automatically refresh these files.

## What the project does

1. Audits and cleans daily electricity-demand and weather records.
2. Builds a leakage-aware supervised dataset from historical lags, rolling statistics, and calendar features.
3. Compares linear, baseline, ensemble, and neural-network regressors with chronological evaluation.
4. Trains a production Ridge Regression pipeline and saves the model and its feature schema.
5. Can generate a forecast for one day after the latest observed date and classify the result as Normal, High, or Critical demand.
6. Serves historical summaries, forecast artifacts, risk information, weather analytics, recommendations, and model experiment results through Flask and a browser dashboard.

The “optimization” part of the project name currently means rule-based planning recommendations. The software does not optimize electricity dispatch, control equipment, issue live grid instructions, or guarantee energy savings.

For a component-level description and system diagram, see [docs/architecture.md](docs/architecture.md). The longer implementation plan is in [docs/implementationpan.md](docs/implementationpan.md).

## Current project snapshot

The checked-in reports describe the following data and model artifacts:

| Item | Current recorded value |
|---|---:|
| Raw observations | 870 daily records |
| Raw date span | 2022-05-01 to 2024-09-18 |
| Cleaned records | 857; 13 zero-demand rows excluded |
| Supervised feature rows | 676 |
| Production feature count | 28 |
| Production algorithm | Ridge Regression, `alpha=0.1`, with `StandardScaler` |
| Saved production model training range | 2022-05-15 to 2024-09-18 |
| Saved forecast | 4,772.77 MW for 2024-09-19 |
| Saved risk classification | Normal; thresholds 6,426.1 MW (90th percentile) and 6,780.1 MW (95th percentile) |

The saved Ridge comparison reports a chronological holdout **MAE of 287.53 MW, RMSE of 357.08 MW, and R² of 0.827** in `outputs/reports/linear_model_comparison.csv`. These are experiment results from a historical split, not a promise of future accuracy. `models/production_model.joblib` is separately trained on all 676 available feature rows, so its metadata does not represent a fresh independent test.

Other checked-in holdout comparisons include a naive previous-day baseline (MAE 297.38 MW, RMSE 382.12 MW, R² 0.802), Linear Regression (MAE 287.97 MW, RMSE 357.68 MW, R² 0.827), Random Forest (MAE 488.46 MW, RMSE 607.27 MW, R² 0.500), and HistGradientBoosting (MAE 489.84 MW, RMSE 609.99 MW, R² 0.496). Cross-validation results are stored separately in `outputs/reports/linear_cv_results.csv` and `outputs/reports/advanced_cv_results.csv`; do not compare a CV score and a holdout score as if they were the same evaluation.

## Repository map

```text
api/app.py                    Flask dashboard and JSON API
app/templates/                Dashboard HTML
app/static/                   Dashboard CSS, JavaScript, and images
data/raw/                     Original demand/weather dataset and description
data/processed/               Cleaned and engineered datasets
docs/                         Architecture and implementation documentation
models/                       Production and experimental model artifacts
outputs/                      Audit reports, experiment reports, charts, predictions
src/data/                     Raw data inspection and cleaning
src/features/                 Time-series feature engineering
src/models/                   Model experiments, evaluation, training, forecasting
src/analytics/                EDA and demand-risk advisory logic
src/utils/config.py           Shared project paths and column configuration
tests/                        Test module placeholders
requirements.txt              Unpinned Python dependencies
run.py                        Empty; no pipeline CLI is implemented
```

`app/dashboard.py` is also empty. The active web application is `api/app.py`.

## Data and feature design

### Input

The bundled input is `data/raw/df_final.csv`, described by `data/raw/power.txt`. The required columns are:

- `DATE`: daily observation date.
- `POWER_DEMAND`: daily peak electricity demand in MW.

Other columns contain weather and source metadata. The raw audit report records two missing calendar dates and 13 zero-demand records. Cleaning does not modify the raw CSV, does not synthesize missing days, and saves excluded invalid/zero-demand records under `outputs/`.

### Cleaning output

`src/data/preprocess.py` writes `data/processed/cleaned_daily_data.csv` and the reports `outputs/cleaning_report.txt`, `outputs/excluded_invalid_records.csv`, and `outputs/excluded_zero_demand_records.csv`. It strips column-name whitespace, validates the date and target columns, converts their types, excludes invalid rows and non-positive demand, removes selected source metadata fields, and sorts the remaining records by date.

### Feature output

`src/features/feature_engineering.py` writes `data/processed/feature_dataset.csv` and `outputs/feature_engineering_report.txt`. It creates 28 model features:

- Demand lags: 1, 2, 3, 7, and 14 days.
- Demand rolling mean: 7 and 14 days; rolling standard deviation: 7 days.
- Calendar values: month, weekday, day of year, weekend flag, and cyclical encodings for month, weekday, and day of year.
- For temperature, humidity, precipitation, wind speed, and solar radiation: previous-day value and three-day historical rolling mean.

Demand and weather rolling features shift observations by one day before aggregation. Missing demand dates remain missing in the calendar reindex; rows without a complete target/features are omitted from the supervised table. The output is intended for one-day-ahead forecasting and does not use target-day weather.

## Architecture and workflow

The processing and serving layers exchange files. Training and forecasting are standalone Python modules; Flask reads their CSV outputs when a dashboard/API request arrives. The API does not load the model or generate a new forecast on demand.

```mermaid
flowchart LR
    Raw[data/raw/df_final.csv] --> Clean[src.data.preprocess]
    Clean --> Daily[data/processed/cleaned_daily_data.csv]
    Daily --> EDA[src.analytics.eda]
    EDA --> Reports[outputs/reports and outputs/figures]
    Daily --> Features[src.features.feature_engineering]
    Features --> FeatureData[data/processed/feature_dataset.csv]
    FeatureData --> Experiments[Model experiments and evaluation]
    Experiments --> ExperimentArtifacts[Metrics, predictions, candidate models]
    FeatureData --> Production[src.models.train_production]
    Production --> Artifacts[Production Joblib model and JSON schema/metadata]
    Daily --> Forecast[src.models.forecast]
    Artifacts --> Forecast
    Forecast --> ForecastCSV[outputs/predictions/next_day_forecast.csv]
    FeatureData --> Risk[src.analytics.risk_advisor]
    ForecastCSV --> Risk
    Risk --> RiskCSV[outputs/predictions/demand_risk_advisory.csv]
    Daily --> API[api/app.py Flask]
    Reports --> API
    ForecastCSV --> API
    RiskCSV --> API
    API --> UI[Dashboard in app/]
```

### Rebuild the data and report artifacts

Run commands from the repository root. Use the same Python environment for all steps.

```powershell
python -m src.data.inspect_dataset
python -m src.data.investigate_data
python -m src.data.preprocess
python -m src.features.feature_engineering
python -m src.analytics.eda
```

### Run model experiments (optional)

These steps write experiment models, prediction CSVs, and comparison reports. They are useful for reproducing the model-insights artifacts but are not prerequisites for fitting the production Ridge model.

```powershell
python -m src.models.linear_models
python -m src.models.train
python -m src.models.tune
python -m src.models.evaluate
```

The evaluation module expects model artifacts produced by the relevant experiment scripts. `src/models/final_validation.py` contains additional validation/reporting logic and may depend on generated artifacts; inspect its inputs before running it in a partial workflow.

### Train the production model and refresh the forecast

First rebuild the cleaned and feature datasets if the raw source has changed. Then run:

```powershell
python -m src.models.train_production
python -m src.models.verify_production
python -m src.models.forecast
python -m src.analytics.risk_advisor
```

This trains Ridge on all rows in `feature_dataset.csv`, saves the model/schema/metadata, creates a next-day forecast from the latest cleaned observation, and classifies that forecast using historical demand quantiles. Training on all available rows is appropriate for artifact production, but it does not provide an independent performance estimate; use the chronological experiment reports for historical evaluation.

These commands are individual entry points, not a single atomic pipeline. The repository's `run.py` is empty, so the user must run the stages in order. Each stage overwrites its fixed output paths.

## Install and run locally

Python 3 is required. The repository does not pin a tested Python or dependency version, so create an isolated environment and install the listed packages:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks environment activation, run the commands through the Python interpreter created inside `.venv`.

Start the dashboard and API from the repository root:

```powershell
python -m api.app
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). The server binds to loopback (`127.0.0.1`) on port `5000` and uses Flask's development server with debug enabled. It is intended for local development, not public deployment. The dashboard reads supplied artifacts; refresh them with the preceding workflow if you need a forecast based on updated data.

`requirements.txt` also includes Streamlit, Plotly, and Jupyter packages. The implemented dashboard is Flask + HTML/CSS/JavaScript; Streamlit is not the active web app.

## Flask API

All routes are in `api/app.py` and return JSON except `/`, which serves the dashboard HTML.

| Method and path | Description |
|---|---|
| `GET /` | Dashboard page. |
| `GET /api/health` | Confirms the Flask process responds; does not validate artifact freshness. |
| `GET /api/dashboard/summary` | Summary of cleaned history: count, average, maximum, latest demand, and latest date. |
| `GET /api/dashboard/demand-history` | Historical date/demand records. Optional `start=YYYY-MM-DD` and `end=YYYY-MM-DD` query parameters filter the series. |
| `GET /api/forecast/latest` | Reads the saved next-day forecast CSV. |
| `GET /api/risk/latest` | Reads the saved risk advisory CSV. |
| `GET /api/weather/analytics` | Computes descriptive weather statistics and weather/demand relationships from cleaned historical data. |
| `GET /api/advisory/recommendations` | Builds rule-based recommendations from historical data plus saved forecast/risk artifacts. |
| `GET /api/model/insights` | Reads saved holdout comparisons, CV summaries, and predictions for dashboard model charts. |

Quick checks after starting the server:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
Invoke-RestMethod http://127.0.0.1:5000/api/dashboard/summary
Invoke-RestMethod http://127.0.0.1:5000/api/forecast/latest
Invoke-RestMethod http://127.0.0.1:5000/api/risk/latest
```

The forecast, risk, recommendation, and model-insights endpoints depend on their corresponding output CSVs. Missing files produce an error response; the health endpoint can still report success while data artifacts are missing or old.

## Important output files

| Path | Contents |
|---|---|
| `data/processed/cleaned_daily_data.csv` | Cleaned observed daily demand and weather. |
| `data/processed/feature_dataset.csv` | Target plus 28 model features. |
| `models/production_model.joblib` | Fitted production Ridge pipeline. |
| `models/production_features.json` | Ordered production feature names expected by the model. |
| `models/production_metadata.json` | Human-readable algorithm, target, training range, row count, and feature count. |
| `outputs/reports/linear_model_comparison.csv` | Chronological holdout results for linear models and baselines. |
| `outputs/reports/advanced_model_comparison.csv` | Chronological holdout results for ensemble models and baseline. |
| `outputs/reports/linear_cv_results.csv`, `outputs/reports/advanced_cv_results.csv` | Time-series cross-validation summary results. |
| `outputs/reports/` | EDA, model comparison, tuning, error, and feature-importance reports. |
| `outputs/figures/` | Demand, weather, prediction, residual, and feature-importance charts. |
| `outputs/predictions/next_day_forecast.csv` | Latest generated forecast artifact. |
| `outputs/predictions/demand_risk_advisory.csv` | Forecast risk labels, thresholds, margins, and advisory text. |
| `outputs/predictions/*test_predictions.csv` | Predictions from historical evaluation runs; not live forecasts. |

## Risk threshold interpretation

`src/analytics/risk_advisor.py` sorts the engineered data chronologically, uses the first 80% of rows to calculate the 90th-percentile “High” and 95th-percentile “Critical” thresholds, and compares the saved forecast with those values. The thresholds are descriptive historical quantiles, not official grid capacity or safety limits. The generated advice is for planning context only.

## Testing status

The repository contains `tests/test_data.py` and `tests/test_models.py`, but both files are currently empty. There are no automated test cases in the checked-in test modules at this time. The presence of `pytest` in `requirements.txt` should not be taken as evidence that the project has passing test coverage.

## Known limitations

- No live data ingestion, scheduled jobs, model serving endpoint, or automatic forecast refresh is implemented.
- Saved data ends 2024-09-18 and the saved forecast is dated 2024-09-19; these artifacts are stale for present-day use.
- The forecast horizon is fixed at one day and weather inputs are historical observations, not target-day weather forecasts.
- Flask routes serve CSV artifacts and perform some analytics, but forecast inference itself is a separate script.
- No freshness check prevents stale artifacts from appearing as the latest forecast.
- Data, models, and reports are coupled through fixed local paths and CSV schemas; there is no database, artifact versioning, or source checksum.
- `run.py` and `app/dashboard.py` are empty; no pipeline CLI or separate dashboard module exists.
- Dependency versions are unpinned. There is no CI, container, deployment configuration, or production WSGI setup in the repository.
- The app runs with Flask debug mode enabled and has no authentication; keep it local unless it is hardened for deployment.
- The risk labels are heuristic and are not operational instructions.

## Project documents

- [Architecture and component flows](docs/architecture.md)
- [Implementation plan, data contract, and backlog](docs/implementationpan.md)
