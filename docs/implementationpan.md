# Implementation Plan: AI-Powered Smart Energy Forecasting and Optimization Platform

## 1. Project Summary

This project is an academic and practical implementation of a one-day-ahead electricity peak-demand forecasting platform for Delhi, India. It combines:

- Daily demand and weather data for 2022-05-01 through 2024-09-18
- A chronological machine-learning pipeline
- Exploratory data analysis and operational reports
- A Ridge Regression production model
- Next-day demand forecasting
- Statistical high/critical-demand risk classification
- A Flask API and browser dashboard
- Unit tests for core data and model behavior

The production target is `POWER_DEMAND` in MW. The forecast horizon is one calendar day ahead. The current production model is an `Ridge(alpha=0.1)` pipeline with `StandardScaler` and 28 engineered features.

## 2. Current Implementation Status

### Implemented

- Raw-data auditing and loading
- Data validation and cleaning
- Chronological feature engineering
- Linear, ensemble, and neural-network experiments
- Time-series holdout and cross-validation
- Production Ridge model training
- Next-day feature construction and prediction
- Demand risk thresholds and advisory generation
- Flask REST API
- HTML/CSS/JavaScript dashboard
- Analytical CSV reports and charts
- Basic pytest coverage

### Needs Completion or Hardening

- Populate `run.py`, which is currently empty, with a safe end-to-end command interface
- Populate `app/dashboard.py`, which is currently empty, or mark it as intentionally deprecated
- Expand and document test coverage
- Add a real orchestrated training/serving workflow
- Add automated model validation gates
- Prevent stale output files from being used as forecasts without freshness checks
- Add configuration for API host, port, paths, and environment-specific settings
- Add robust handling for missing, duplicate, and out-of-order source data
- Add logging and structured error responses
- Add deployment instructions and CI configuration

## 3. Goals and Success Criteria

### Functional Goals

1. Reproduce the cleaned daily dataset from the raw source.
2. Generate a leakage-safe supervised feature dataset.
3. Compare baseline and machine-learning models using chronological validation.
4. Train a documented production model on all available historical records.
5. Generate a positive next-day demand forecast using only historical information.
6. Classify the forecast as Normal, High, or Critical demand.
7. Serve historical data, forecast, and advisory information through a browser and REST API.
8. Preserve audit artifacts for all transformations and exclusions.

### Quantitative Acceptance Criteria

- Raw and cleaned datasets must retain the correct target and date columns.
- Feature engineering must create exactly 28 production features.
- No supervised row may contain missing model features or target values.
- No target-day or future weather/demand value may be used in model features.
- A valid production run must save the model, feature list, and metadata.
- A forecast must be positive, finite, and dated one day after the latest observed demand date.
- Risk thresholds must be calculated from the chronological training partition only.
- API forecast and risk endpoints must return HTTP 200 when artifacts exist and HTTP 404 for missing forecast artifacts.

### Quality Acceptance Criteria

- All scripts must return a non-zero exit code and clear error message on invalid input.
- Tests must pass in an isolated environment.
- Generated reports must be deterministic for fixed source data and model settings.
- Sensitive credentials must not be stored in source code.
- Documentation must contain setup, execution, API, and troubleshooting instructions.

## 4. Repository Layout

```text
AI_Smart_Energy_Forecasting/
├── api/
│   ├── app.py                 # Flask dashboard/API application
│   └── __init__.py
├── app/
│   ├── dashboard.py           # Currently empty; consolidate or deprecate
│   ├── static/
│   │   ├── css/style.css      # Dashboard styling
│   │   └── js/app.js          # Dashboard data loading and charts
│   └── templates/index.html   # Dashboard interface
├── data/
│   ├── raw/df_final.csv       # Source observations
│   ├── raw/power.txt          # Dataset description
│   └── processed/             # Cleaning and feature outputs
├── docs/
│   └── implementationpan.md   # This implementation plan
├── models/
│   ├── production_model.joblib
│   ├── production_features.json
│   ├── production_metadata.json
│   └── Experimental model artifacts
├── notebooks/                 # Optional exploratory notebooks
├── outputs/
│   ├── cleaning_report.txt
│   ├── feature_engineering_report.txt
│   ├── figures/               # EDA and diagnostic plots
│   ├── reports/               # Metrics and analytical summaries
│   └── predictions/           # Test and production forecasts
├── src/
│   ├── analytics/             # EDA, peak detection and advisory logic
│   ├── data/                  # Dataset audit, loading and cleaning
│   ├── features/              # Time-series feature engineering
│   ├── models/                # Training, tuning, evaluation and forecasting
│   ├── utils/config.py        # Shared project paths and constants
│   └── __init__.py
├── tests/
│   ├── test_data.py
│   └── test_models.py
├── requirements.txt
├── run.py                     # Currently empty; implement orchestration CLI
└── README.md                  # Add end-user setup documentation
```

## 5. Data Contract

### Raw Data

The source is `data/raw/df_final.csv`.

Required columns:

- `DATE`: Observation date
- `POWER_DEMAND`: Peak demand in MW

Additional weather columns are supplied by the source. The dataset description is in `data/raw/power.txt`.

### Cleaned Data

The cleaned dataset is `data/processed/cleaned_daily_data.csv`.

It must:

- Contain a valid `DATE` datetime column
- Contain a positive numeric `POWER_DEMAND` for modelling rows
- Be sorted chronologically
- Preserve original raw data without mutation
- Exclude records with invalid date or demand values
- Exclude zero-demand observations from the modelling set
- Preserve excluded records in audit CSV files

### Target

- Name: `POWER_DEMAND`
- Unit: MW
- Forecast horizon: Next calendar day

### Current Cleaned Data Profile

From `outputs/cleaning_report.txt`:

- Original records: 870
- Invalid date/demand records: 0
- Zero-demand records excluded: 13
- Negative-demand records: 0
- Final modelling records: 857
- Date range: 2022-05-01 to 2024-09-18
- Mean demand: 5215.88 MW
- Median demand: 5115 MW
- Maximum demand: 8568 MW

Dropped identifier or source-specific columns:

- `preciptype`
- `name`
- `datetime`
- `sunrise`
- `sunset`
- `description`
- `stations`

## 6. Data-Cleaning Implementation

Primary implementation: `src/data/preprocess.py`.

### Steps

1. Strip whitespace from source column names.
2. Validate that `DATE` and `POWER_DEMAND` exist.
3. Convert dates with `pd.to_datetime(..., errors="coerce")`.
4. Convert target values with `pd.to_numeric(..., errors="coerce")`.
5. Separate invalid date/target rows into `excluded_invalid_records.csv`.
6. Identify zero-demand rows and save them to `excluded_zero_demand_records.csv`.
7. Identify negative-demand rows for audit.
8. Remove invalid, zero, and negative-demand records from modelling data.
9. Remove unsuitable source metadata and identifier fields.
10. Sort by date and save `cleaned_daily_data.csv`.
11. Write `cleaning_report.txt`.

### Cleaning Rules for Future Updates

- Never overwrite `data/raw/df_final.csv`.
- Do not fill missing calendar dates with synthetic demand observations.
- Do not impute missing weather values into the production model dataset without documenting an approved strategy.
- Check and remove duplicate `(DATE, source_id)` combinations when source structure expands.
- Validate data ranges, units, and column types before training.
- Keep an immutable copy or checksum of the accepted raw input.

## 7. Feature-Engineering Implementation

Primary implementation: `src/features/feature_engineering.py`.

### Calendar

- Reindex observed records over the continuous date range.
- Keep unavailable demand days explicit rather than filling them with fabricated values.
- Create month, weekday, day-of-year, and weekend features.
- Create sine/cosine encodings for month, weekday, and day of year.

### Demand Features

- `DEMAND_LAG_1`
- `DEMAND_LAG_2`
- `DEMAND_LAG_3`
- `DEMAND_LAG_7`
- `DEMAND_LAG_14`
- `DEMAND_ROLLING_MEAN_7`
- `DEMAND_ROLLING_MEAN_14`
- `DEMAND_ROLLING_STD_7`

All demand lag and rolling features use historical observations only. Rolling inputs must shift demand before calculating aggregates.

### Weather Features

For `temp`, `humidity`, `precip`, `windspeed`, and `solarradiation`:

- One-day lag
- Three-day historical rolling mean

Weather values are shifted with `shift(1)` and therefore must not include target-day observations.

### Feature Matrix

The supervised dataset is `data/processed/feature_dataset.csv`.

Current profile:

- 676 supervised records
- 872 full-calendar days
- 28 model features
- 8 calendar/demand rolling features plus cyclical encodings
- No missing values in the final feature matrix

The earliest supervised record is 2022-05-15. The latest is 2024-09-18.

### Leakage Constraints

- Never use `POWER_DEMAND` from the forecast date.
- Never use target-day weather observations.
- Never calculate rolling statistics with the current target row included.
- Ensure complete feature rows are dropped only before or after splits according to chronology, never through a cross-split transformation leak.

## 8. Modeling Strategy

### Experimental Models

The project contains implementations for:

- Naive previous-day baseline
- Seven-day seasonal naive baseline
- Linear Regression
- Ridge Regression
- Random Forest
- Extra Trees
- HistGradientBoosting
- MLP Neural Network

Validation policy:

- Preserve the final 20% of rows as an untouched test set.
- Use `TimeSeriesSplit(n_splits=5)` for training cross-validation.
- Fit preprocessing pipelines only inside training folds.
- Rank models using RMSE as the primary metric.
- Report MAE and R² alongside RMSE.

### Current Linear Experiment Results

The 20% chronological test set produced:

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Ridge Regression | 287.53 | 357.08 | 0.8272 |
| Linear Regression | 287.97 | 357.68 | 0.8266 |
| Naive Baseline | 297.38 | 382.12 | 0.8021 |
| Seasonal Naive | 615.23 | 742.63 | 0.2524 |

Ridge Regression is the selected production model because it is the strongest simple interpretable baseline in the linear experiment and provides regularization for correlated weather and calendar features.

### Advanced Model Comparison

The recorded advanced test comparison shows:

- Naive Baseline: MAE 297.38, RMSE 382.12, R² 0.8021
- Random Forest: MAE 488.46, RMSE 607.27, R² 0.5001
- HistGradientBoosting: MAE 489.84, RMSE 609.99, R² 0.4956
- Extra Trees: MAE 520.65, RMSE 646.49, R² 0.4334

The tuned MLP result reported MAE 406.57, RMSE 507.58, and R² 0.6508. These more complex models did not outperform Ridge in the held-out test data.

## 9. Production Model

Primary implementation: `src/models/train_production.py`.

### Specification

- Model name: Ridge Regression
- Estimator: `sklearn.linear_model.Ridge`
- Alpha: `0.1`
- Preprocessing: `StandardScaler`
- Training records: 676
- Features: 28
- Training date range: 2022-05-15 to 2024-09-18
- Artifacts:
  - `models/production_model.joblib`
  - `models/production_features.json`
  - `models/production_metadata.json`

### Training Behavior

- Load `data/processed/feature_dataset.csv`.
- Exclude `DATE` and `POWER_DEMAND`.
- Verify all remaining features are numeric and complete.
- Fit one pipeline containing scaling and Ridge.
- Train on every valid supervised record.
- Save model, ordered feature names, and metadata.

### Production Caveat

The final production model is trained on all available historical rows rather than retaining a test set. Therefore, it is a fitted production artifact, not a fresh holdout-performance claim.

## 10. Next-Day Forecast Workflow

Primary implementation: `src/models/forecast.py`.

### Steps

1. Load `data/processed/cleaned_daily_data.csv`.
2. Sort and remove duplicate dates.
3. Set the latest observed date as the source date.
4. Set the forecast date to latest date plus one day.
5. Reindex through the forecast date over a continuous calendar.
6. Build historical demand lags and rolling features.
7. Build lagged weather features.
8. Build calendar features and cyclical encodings.
9. Load the production model and exact ordered feature list.
10. Reject missing or non-finite forecast features.
11. Predict and reject non-positive or non-finite results.
12. Save `outputs/predictions/next_day_forecast.csv`.

### Current Recorded Forecast

- Forecast date: 2024-09-19
- Predicted peak demand: 4772.77 MW
- Model: Ridge Regression
- Alpha: 0.1
- Future weather observations used: No

## 11. Risk Advisory Workflow

Primary implementation: `src/analytics/risk_advisor.py`.

### Threshold Policy

Thresholds are derived from the original chronological training portion of the feature dataset:

- High threshold: 90th percentile of `POWER_DEMAND`
- Critical threshold: 95th percentile of `POWER_DEMAND`

No holdout target values are used to calculate operational thresholds.

### Classification

- Critical if predicted demand is at or above the 95th percentile.
- High if predicted demand is below the critical threshold but at or above the 90th percentile.
- Normal otherwise.

### Advisory Output

Saved to `outputs/predictions/demand_risk_advisory.csv`:

- Forecast date
- Predicted demand
- High and critical thresholds
- Risk category and risk level
- Threshold margins
- Recommended action text

### Current Recorded Risk

- High threshold: 6426.10 MW
- Critical threshold: 6780.10 MW
- Forecasted demand: 4772.77 MW
- Classification: Normal Demand

## 12. Flask API and Dashboard

Primary implementation: `api/app.py`.

### Dashboard Routes

- `GET /`: Render `app/templates/index.html`

### API Routes

| Method | Route | Success | Failure |
|---|---|---|---|
| GET | `/api/health` | API status JSON | 500 only for server faults |
| GET | `/api/dashboard/summary` | Historical KPI summary | 500 for malformed/missing data |
| GET | `/api/dashboard/demand-history` | Date-filtered demand records | 500 for malformed/missing data |
| GET | `/api/forecast/latest` | Latest next-day forecast | 404 if forecast CSV missing |
| GET | `/api/risk/latest` | Latest risk and advisory | 404 if advisory CSV missing |

### Optional Historical Filters

`/api/dashboard/demand-history` accepts:

- `start`: Inclusive ISO date lower bound
- `end`: Inclusive ISO date upper bound

### API Response Guidelines

- Use JSON for all API responses.
- Include a clear `error` field for failures.
- Return 404 for absent required artifacts.
- Return 500 for valid-route processing failures.
- Add rate limiting and authentication before deployment to an exposed network.

### Frontend

The dashboard uses:

- HTML/CSS in `app/templates` and `app/static/css`
- Vanilla JavaScript in `app/static/js/app.js`
- Chart.js for browser charts
- API calls for summary, historical data, forecast, and risk status

The frontend should remain a read-only presentation layer. It must not contain model logic or generate forecast features.

## 13. Pipeline Commands

### Setup

```powershell
cd C:\Users\Vishwanath\Downloads\AI_Smart_Energy_Forecasting
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Run Individual Stages

```powershell
python -m src.data.preprocess
python -m src.analytics.eda
python -m src.features.feature_engineering
python -m src.models.linear_models
python -m src.models.tune
python -m src.models.train
python -m src.models.train_production
python -m src.models.forecast
python -m src.analytics.risk_advisor
```

### Start Flask

```powershell
python api/app.py
```

Open:

- Dashboard: http://127.0.0.1:5000
- Health: http://127.0.0.1:5000/api/health
- Latest forecast: http://127.0.0.1:5000/api/forecast/latest
- Latest risk: http://127.0.0.1:5000/api/risk/latest

### Run Tests

```powershell
pytest -q
```

## 14. Recommended End-to-End Orchestrator

`run.py` should become the only recommended entry point for local execution. It should provide subcommands rather than executing every heavy stage silently.

Recommended CLI shape:

```text
python run.py clean
python run.py eda
python run.py features
python run.py train
python run.py evaluate
python run.py production
python run.py forecast
python run.py risk
python run.py all
python run.py serve
python run.py test
```

### `clean` Subcommand

- Validate source files
- Run data cleaning
- Write cleaned data and audit reports
- Print a summary and exit non-zero on failure

### `features` Subcommand

- Require cleaned data
- Run feature engineering
- Validate feature count and missing values
- Write processed feature data and report

### `train` Subcommand

- Run linear and advanced model experiments
- Preserve chronological splits
- Save experiment reports and models
- Do not replace the production model unless promoted intentionally

### `production` Subcommand

- Require engineered data
- Run final production training
- Save model/version metadata
- Update the model only after validation checks pass

### `forecast` Subcommand

- Load the production model and features
- Validate artifact freshness
- Generate a next-day forecast
- Run risk classification

### `serve` Subcommand

- Start Flask on configured host and port
- Use debug mode only for local development

## 15. Testing Plan

### Unit Tests

Add tests for:

- Required raw columns
- Date coercion and invalid-row removal
- Zero-demand exclusion and audit preservation
- Cleaned dataset sorting
- Duplicate date handling
- Feature lag calculations
- Rolling feature history window correctness
- Absence of target-day weather leakage
- 28 expected feature names
- Complete feature matrix
- Chronological train/test partition
- Metric calculations
- Ridge configuration and fitted feature count
- Forecast date is latest date plus one day
- Rejection of missing forecast features
- Rejection of non-positive forecasts
- Risk threshold classification boundaries
- API health and JSON response shapes
- API 404 behavior for absent artifacts

### Integration Tests

- Raw data → clean data
- Clean data → feature data
- Feature data → production model
- Production model → next-day forecast
- Forecast → risk advisory
- Forecast/advisory → Flask API

### Validation Tests

- Re-run the pipeline with fixed source data and compare hashes or tolerances for reports.
- Confirm no file in `data/raw` changes.
- Confirm no future-demand or current-demand values enter feature rows.
- Confirm final test split remains untouched during tuning.
- Confirm API start and all routes respond locally.

## 16. Security and Reliability Requirements

- Do not commit credentials or API keys.
- Pin major dependencies or use a lock file for repeatable environments.
- Validate CSV headers and row types before processing.
- Use bounded, finite numeric values for predictions.
- Return friendly errors instead of stack traces in public API responses.
- Add request logging without logging full sensitive payloads.
- Add size limits and data-schema checks for future uploaded datasets.
- Run the dashboard behind a production WSGI server when no longer local-only.
- Add HTTPS and authentication if deployed beyond a trusted network.

## 17. Operations and Monitoring

### Required Operational Metadata

For each production model version, retain:

- Training start and end dates
- Training record count
- Feature schema
- Model parameters
- Training timestamp
- Source data checksum
- Package versions
- Holdout metrics
- Forecast generation timestamp
- Forecast freshness and source-date window

### Runtime Alerts

Add alerts for:

- Source-data update failure
- Missing forecast-day history
- Missing required weather columns
- Missing values in model features
- Prediction outside a configured physical or historical range
- Sudden forecast error or distribution drift
- Risk threshold changes
- API artifact-read failures

### Freshness Policy

Before serving or forecasting, validate that:

- The latest historical date is not unexpectedly old.
- The forecast date follows the latest observed date by exactly one day.
- The model feature list matches the loaded model.
- The risk file corresponds to the current forecast file.

## 18. Deployment Plan

### Local Development

- Flask development server
- Local `.venv`
- Static browser dashboard
- CSV and joblib files

### Staged Deployment

1. Build a clean Python environment from `requirements.txt`.
2. Run data checks and tests.
3. Generate cleaned and feature datasets.
4. Train and validate all candidate models.
5. Promote the Ridge pipeline as the versioned production artifact.
6. Generate and validate next-day forecast and risk output.
7. Start Flask using a production WSGI server.
8. Verify health, forecast, risk, summary, and history endpoints.

### Container Option

Add a `Dockerfile` and `docker-compose.yml` for deployment. The container should:

- Start from a pinned Python base image
- Install `requirements.txt`
- Copy source and accepted data artifacts
- Expose port 5000
- Use a non-root user
- Use a production WSGI server such as Gunicorn
- Mount or generate output/model artifacts through a documented volume

A Windows-native `Waitress` deployment is another practical option for this environment.

## 19. CI/CD Recommendations

Add a pipeline that runs:

1. Python syntax compilation
2. `pytest -q`
3. Data contract validation
4. Leakage checks
5. Training smoke test
6. Forecast smoke test
7. API health test
8. Artifact schema checks

Protect merging on test failure. Add scheduled forecasting after source data refresh.

## 20. Documentation Deliverables

Update `README.md` to include:

- Project overview
- Architecture diagram
- Dataset description and source
- Setup instructions
- Command-line workflow
- API examples
- Model methodology and metrics
- Limitations and assumptions
- Output directory map
- Troubleshooting guide
- License and academic use statement

Additional optional documents:

- `docs/data_dictionary.md`
- `docs/model_card.md`
- `docs/api.md`
- `docs/deployment.md`
- `docs/limitations.md`

## 21. Backlog and Prioritized Work

### Priority 1: Correctness and Reproducibility

1. Implement `run.py` subcommands or an equivalent orchestrator.
2. Add strict schema validation for source and processed datasets.
3. Centralize paths and runtime configuration.
4. Add leakage assertions and forecast freshness checks.
5. Add atomic file writes for models, CSVs, and reports.
6. Replace or remove the empty `app/dashboard.py` module.

### Priority 2: Testing and Quality

1. Expand unit coverage to feature, model, and API boundaries.
2. Add integration tests for the complete pipeline.
3. Add CI configuration.
4. Add test fixtures for small synthetic datasets.
5. Add deterministic report and model smoke tests.

### Priority 3: Production Operations

1. Version model artifacts with timestamps and source checksums.
2. Add model promotion and rollback behavior.
3. Add logging and monitoring.
4. Add production WSGI deployment.
5. Add alerting for data drift and stale forecasts.

### Priority 4: Product Features

1. Add selectable forecast horizons.
2. Add prediction intervals or uncertainty estimates.
3. Add direct model-comparison view to the dashboard.
4. Add downloadable forecasts and reports.
5. Add date-range model backtesting.
6. Add weather forecast input only if the horizon and source are explicitly available.

## 22. Known Limitations

- The project uses historical weather observations and only lagged/rolling weather features for one-day forecasting.
- The current system does not automatically retrieve live weather or live demand data.
- Missing calendar dates are not fabricated in the cleaned/feature process.
- The original source has 13 excluded zero-demand observations and 2 missing calendar dates.
- The linear model assumes a roughly stable relationship between engineered features and demand.
- A recorded forecast is only for the latest source date plus one day and becomes stale as new observations arrive.
- The dashboard currently depends on pre-generated CSV artifacts rather than live model inference.
- Ridge is strong in the available experiment, but model performance must be periodically revalidated on future data.
- Threshold classification is heuristic and should be reviewed by operational domain experts before real-world decisions.

## 23. Definition of Done

The implementation is complete when:

- Raw data is audited and never modified.
- Cleaned and supervised datasets are reproducible.
- Data leakage checks pass.
- Automated tests cover cleaning, features, model training, forecasting, risk, and API behavior.
- A chronological holdout and cross-validation report is retained.
- A production Ridge model is trained and its feature schema is recorded.
- A current next-day forecast and matching risk advisory are generated.
- Flask health, summary, history, forecast, and risk endpoints work.
- The browser dashboard displays all required data from API endpoints.
- Setup, execution, API, and troubleshooting documentation is complete.
- Deployment and monitoring guidance is included.
- No known implementation gap is hidden in empty entry-point modules or undocumented outputs.
