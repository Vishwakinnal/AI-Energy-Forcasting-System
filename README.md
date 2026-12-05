# AI-Powered Smart Energy Forecasting and Optimization Platform Using Machine Learning

## 1. Project Overview

The **AI-Powered Smart Energy Forecasting and Optimization Platform Using Machine Learning** is a machine-learning-based electricity demand forecasting system designed to analyze historical electricity consumption and weather conditions to predict next-day peak electricity demand.

The project uses historical electricity demand, weather variables, time-series feature engineering, and machine-learning algorithms to estimate electricity demand and classify forecast demand into risk categories.

A Flask-based web application provides a dashboard for visualizing historical demand, forecast information, model insights, weather analytics, and demand-risk advisories.

The system is developed as an academic project to demonstrate the application of machine learning, time-series analysis, data analytics, and web technologies in energy-demand forecasting.

**Important:** The current implementation uses historical data and saved forecast artifacts. It does not provide live electricity data ingestion or automatic real-time forecasting.

## 2. Project Objectives

- Analyze historical electricity demand and weather data.
- Perform data cleaning and preprocessing.
- Develop time-series features for one-day-ahead demand forecasting.
- Implement and compare multiple machine-learning models.
- Evaluate forecasting performance using MAE, RMSE, and R².
- Develop a production Ridge Regression model.
- Classify predicted demand using historical demand thresholds.
- Develop an interactive web dashboard using Flask, HTML, CSS, and JavaScript.
- Present demand trends, forecast results, model comparisons, and risk advisories.

## 3. Dataset Description

The project uses a historical Delhi electricity peak-demand dataset containing electricity demand and associated weather information.

### Dataset Details

| Parameter | Description |
|---|---|
| Dataset | Delhi Peak Power Demand with Weather Conditions |
| Date range | 01 May 2022 – 18 September 2024 |
| Original records | 870 |
| Original columns | 35 |
| Target variable | POWER_DEMAND |
| Target unit | MW |
| Cleaned records | 857 |
| Forecast horizon | One day ahead |

### Input Attributes

- DATE – Daily observation date.
- POWER_DEMAND – Daily peak electricity demand in MW.
- Temperature
- Humidity
- Precipitation
- Wind speed
- Solar radiation

Other source metadata fields are removed where they are not required for modelling.

## 4. Technologies Used

| Category | Technologies |
|---|---|
| Programming language | Python |
| Data processing | Pandas, NumPy |
| Machine learning | Scikit-learn |
| Model serialization | Joblib |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Data visualization | Matplotlib, Seaborn, Plotly |
| Development environment | Visual Studio Code |
| Version control | Git and GitHub |

The implemented dashboard uses Flask with HTML, CSS, and JavaScript. Streamlit is listed among the dependencies but is not the active dashboard framework.

## 5. System Architecture

The system consists of the following major components:

1. **Data Collection:** Loads the historical electricity demand and weather dataset.
2. **Data Preprocessing:** Cleans records, validates dates, handles invalid values, and prepares the dataset.
3. **Feature Engineering:** Creates historical demand, weather, rolling statistical, and calendar features.
4. **Model Development:** Trains and compares machine-learning models.
5. **Forecast Generation:** Uses the saved production Ridge Regression model to generate a one-day-ahead forecast.
6. **Risk Analysis:** Compares forecast demand against historical demand thresholds.
7. **Dashboard:** Displays historical demand, forecast results, model insights, weather analytics, and recommendations.

The processing and serving layers communicate through generated CSV artifacts. The Flask API reads the saved artifacts; it does not independently load the production model and generate a fresh prediction for every request.

### 5.1 System Context Diagram

The System Context Diagram illustrates the interaction between the external data source, the Smart Energy Forecasting Platform, its machine-learning forecasting component, and the end user.

It provides a high-level representation of how historical electricity demand and weather data enter the system, how the platform processes the information, and how forecast results, demand-risk classifications, and analytical insights are presented through the web dashboard.

**Figure 1: System Context Diagram of the Proposed Smart Energy Forecasting Platform**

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

### 5.2 System Workflow

The major processing workflow is:

1. Historical demand and weather data are loaded.
2. Data preprocessing is performed.
3. Time-series and weather features are generated.
4. Machine-learning models are trained and evaluated.
5. The selected production model generates the next-day forecast.
6. Historical demand thresholds are used for risk classification.
7. Forecast and analytical results are stored as output artifacts.
8. The Flask dashboard displays the generated information.

## 6. Data Preprocessing and Feature Engineering

The preprocessing module performs:

- Column-name normalization.
- Date and target-variable validation.
- Data-type conversion.
- Removal of invalid records.
- Exclusion of zero and non-positive demand records.
- Sorting of observations chronologically.
- Generation of cleaning reports.

The feature-engineering module creates 28 input features.

### Demand Features

- DEMAND_LAG_1
- DEMAND_LAG_2
- DEMAND_LAG_3
- DEMAND_LAG_7
- DEMAND_LAG_14
- DEMAND_ROLLING_MEAN_7
- DEMAND_ROLLING_MEAN_14
- DEMAND_ROLLING_STD_7

### Calendar Features

- MONTH
- DAY_OF_WEEK
- DAY_OF_YEAR
- IS_WEEKEND
- MONTH_SIN
- MONTH_COS
- WEEKDAY_SIN
- WEEKDAY_COS
- DAY_OF_YEAR_SIN
- DAY_OF_YEAR_COS

### Weather Features

Historical lag and rolling-average features are created for:

- Temperature
- Humidity
- Precipitation
- Wind speed
- Solar radiation

Rolling features use shifted historical observations to avoid using target-day information.

The final supervised feature dataset contains the target variable and the 28 engineered model features.

## 7. Machine-Learning Models

The project evaluates multiple forecasting approaches:

| Model | Purpose |
|---|---|
| Naive Forecast | Uses the previous day's demand as the prediction |
| Seasonal Naive | Uses historical seasonal demand |
| Linear Regression | Provides a linear modelling baseline |
| Ridge Regression | Regularized linear forecasting model |
| Random Forest | Ensemble-based nonlinear forecasting |
| Extra Trees | Randomized tree ensemble |
| HistGradientBoosting | Gradient-boosted tree model |
| MLP Regressor | Neural-network-based regression |

### Production Model

The selected production model is **Ridge Regression with alpha = 0.1**, implemented using a Scikit-learn pipeline.

The pipeline contains:

1. StandardScaler
2. Ridge Regression

The production model is trained using all 676 available feature rows and saved as:

`models/production_model.joblib`

The ordered model feature names are saved separately. Production training on all available rows is intended for artifact generation and is not an independent performance evaluation.

## 8. Model Evaluation

The models are evaluated using chronological holdout comparisons.

The following results are recorded in the repository's model-comparison reports:

| Model | MAE (MW) | RMSE (MW) | R² |
|---|---:|---:|---:|
| Naive Forecast | 297.38 | 382.12 | 0.802 |
| Linear Regression | 287.97 | 357.68 | 0.827 |
| Random Forest | 488.46 | 607.27 | 0.500 |
| HistGradientBoosting | 489.84 | 609.99 | 0.496 |

### Evaluation Interpretation

- Linear Regression achieved lower MAE and RMSE than the Naive baseline in the reported comparison.
- Random Forest and HistGradientBoosting performed less effectively on this particular holdout split.
- Cross-validation results are maintained separately from chronological holdout results.
- Cross-validation and holdout scores should not be treated as directly interchangeable.

The saved production model is fitted on all available feature rows, so its training metadata should not be presented as an independent test result.

## 9. Forecasting and Demand-Risk Analysis

The forecasting module generates a one-day-ahead electricity demand prediction using the latest available historical observations.

The risk-advisory module classifies predicted demand using historical demand quantiles.

The thresholds are calculated using the first 80% of chronologically ordered engineered observations:

- High-demand threshold: 90th percentile.
- Critical-demand threshold: 95th percentile.

These thresholds are historical statistical indicators. They are not official electricity-grid capacity limits or safety thresholds.

The system generates risk categories and advisory messages to support demand monitoring and planning.

## 10. Dashboard Features

The Flask-based dashboard provides the following functionality:

1. **Demand Overview:** Displays historical demand summaries and important demand indicators.
2. **Demand History:** Visualizes historical electricity demand.
3. **Forecast:** Displays the saved next-day demand prediction.
4. **Risk Monitoring:** Shows risk categories, thresholds, and advisory messages.
5. **Weather Analytics:** Presents historical weather statistics and weather-demand relationships.
6. **Model Insights:** Displays saved model comparison and evaluation results.
7. **Recommendations:** Generates rule-based demand-management recommendations using historical and saved forecast information.

The dashboard frontend is developed using HTML, CSS, and JavaScript, while Flask handles backend routes and JSON API responses.

## 11. Repository Structure

```text
AI_Smart_Energy_Forecasting/
│
├── api/
│   └── app.py
│
├── app/
│   ├── templates/
│   └── static/
│       ├── css/
│       ├── js/
│       └── images/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│   └── architecture.md
│
├── models/
│
├── outputs/
│   ├── figures/
│   ├── predictions/
│   └── reports/
│
├── src/
│   ├── data/
│   ├── features/
│   ├── models/
│   ├── analytics/
│   └── utils/
│
├── tests/
│
├── .gitignore
├── README.md
├── requirements.txt
└── run.py
```

`run.py` and `app/dashboard.py` are currently empty. The active Flask application is `api/app.py`.

## 12. Installation and Execution

### Prerequisites

- Python 3
- Git
- Visual Studio Code (recommended)

### Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd AI_Smart_Energy_Forecasting
```

Replace the repository URL with the actual GitHub repository URL.

### Create a Virtual Environment

```powershell
py -m venv .venv
```

### Activate the Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Run the Flask Application

Execute from the repository root:

```bash
python -m api.app
```

Open the dashboard in a browser:

```text
http://127.0.0.1:5000
```

The application uses Flask's development server and is intended for local development.

## 13. Flask API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Dashboard page |
| GET | `/api/health` | Backend health status |
| GET | `/api/dashboard/summary` | Historical demand summary |
| GET | `/api/dashboard/demand-history` | Historical demand records |
| GET | `/api/forecast/latest` | Latest saved forecast |
| GET | `/api/risk/latest` | Latest saved risk advisory |
| GET | `/api/weather/analytics` | Historical weather analytics |
| GET | `/api/advisory/recommendations` | Rule-based recommendations |
| GET | `/api/model/insights` | Saved model evaluation insights |

### API Verification

Example health-check request:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

Example forecast request:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/forecast/latest
```

Example risk request:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/risk/latest
```

The forecast and risk endpoints depend on previously generated output artifacts.

## 14. Important Project Outputs

| File | Description |
|---|---|
| `data/processed/cleaned_daily_data.csv` | Cleaned historical dataset |
| `data/processed/feature_dataset.csv` | Engineered model features |
| `models/production_model.joblib` | Saved production Ridge pipeline |
| `models/production_features.json` | Ordered production feature names |
| `models/production_metadata.json` | Production model metadata |
| `outputs/reports/linear_model_comparison.csv` | Linear-model and baseline comparison |
| `outputs/reports/advanced_model_comparison.csv` | Advanced-model comparison |
| `outputs/reports/linear_cv_results.csv` | Linear-model cross-validation results |
| `outputs/reports/advanced_cv_results.csv` | Advanced-model cross-validation results |
| `outputs/predictions/next_day_forecast.csv` | Saved next-day forecast |
| `outputs/predictions/demand_risk_advisory.csv` | Saved demand-risk advisory |
| `outputs/figures/` | Generated analysis and model charts |

## 15. Current Limitations

- The dataset contains historical observations only, ending on 18 September 2024.
- The saved forecast artifact is dated 19 September 2024.
- The application does not ingest live electricity demand data.
- Automatic scheduled model retraining is not implemented.
- The forecast horizon is limited to one day.
- Weather features are based on historical observations rather than target-day weather forecasts.
- The Flask API reads saved CSV artifacts instead of performing model inference on each request.
- The system does not automatically detect stale forecast artifacts.
- The risk thresholds are historical statistical indicators, not official grid-operational limits.
- The repository does not currently contain automated test cases in its test modules.
- Dependency versions are not pinned.
- The Flask development server is not configured for public production deployment.

## 16. Future Scope

Possible future research and development directions include:

- Integration of live electricity-demand datasets.
- Automated forecasting and scheduled model retraining.
- Integration of weather forecasts.
- Advanced time-series forecasting models.
- Improved model validation using additional datasets.
- Deployment using a production-ready web server.

These are possible extensions and are not claimed as implemented project features.

## 17. Project Team

**Department:** Information Science and Engineering

**Institution:** Sir M. Visvesvaraya Institute of Technology, Bengaluru

### Project Members

- Vishwanath C. Kinnal
- Srujan R. Bhakti
- Santhosh
- Putta Hema Durga Sai

## 18. Conclusion

The AI-Powered Smart Energy Forecasting and Optimization Platform Using Machine Learning demonstrates how historical electricity demand and weather information can be processed to develop a machine-learning-based demand forecasting system.

Through data preprocessing, time-series feature engineering, model comparison, Ridge Regression, historical risk analysis, and a Flask-based dashboard, the project provides an integrated platform for electricity-demand analysis and next-day forecasting.

The project demonstrates the practical application of machine learning and web technologies to an energy-management problem while identifying the limitations of historical-data-based forecasting.

---

**Academic Project:** AI-Powered Smart Energy Forecasting and Optimization Platform Using Machine Learning

**Department:** Information Science and Engineering

**Institution:** Sir M. Visvesvaraya Institute of Technology, Bengaluru
