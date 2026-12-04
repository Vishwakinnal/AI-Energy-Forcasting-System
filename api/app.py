
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template, request


# ==================================================
# PROJECT PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

FRONTEND_DIR = PROJECT_ROOT / "app"
TEMPLATE_DIR = FRONTEND_DIR / "templates"
STATIC_DIR = FRONTEND_DIR / "static"

CLEANED_DATA_PATH = (
    PROJECT_ROOT / "data" / "processed" / "cleaned_daily_data.csv"
)

FORECAST_PATH = (
    PROJECT_ROOT / "outputs" / "predictions" / "next_day_forecast.csv"
)

RISK_PATH = (
    PROJECT_ROOT / "outputs" / "predictions" / "demand_risk_advisory.csv"
)

# MODEL EVALUATION FILES

LINEAR_COMPARISON_PATH = (
    PROJECT_ROOT / "outputs" / "reports" /
    "linear_model_comparison.csv"
)

ADVANCED_COMPARISON_PATH = (
    PROJECT_ROOT / "outputs" / "reports" /
    "advanced_model_comparison.csv"
)

BASE_COMPARISON_PATH = (
    PROJECT_ROOT / "outputs" / "reports" /
    "model_comparison.csv"
)

LINEAR_CV_PATH = (
    PROJECT_ROOT / "outputs" / "reports" /
    "linear_cv_results.csv"
)

ADVANCED_CV_PATH = (
    PROJECT_ROOT / "outputs" / "reports" /
    "advanced_cv_results.csv"
)

LINEAR_PREDICTIONS_PATH = (
    PROJECT_ROOT / "outputs" / "predictions" /
    "linear_test_predictions.csv"
)



# ==================================================
# FLASK APPLICATION
# ==================================================

app = Flask(
    __name__,
    template_folder=str(TEMPLATE_DIR),
    static_folder=str(STATIC_DIR),
    static_url_path="/static"
)


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def read_csv_file(path):
    """Read a CSV file and check whether it exists."""

    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

    return pd.read_csv(path)


def find_column(dataframe, possible_names):
    """Find a column without depending on capitalization."""

    column_lookup = {
        str(column).strip().lower(): column
        for column in dataframe.columns
    }

    for name in possible_names:
        key = name.strip().lower()

        if key in column_lookup:
            return column_lookup[key]

    return None


def safe_float(value):
    """Convert a value into a float, or return None."""

    number = pd.to_numeric(value, errors="coerce")

    if pd.isna(number):
        return None

    return round(float(number), 2)


# ==================================================
# LATEST FORECAST
# ==================================================

def get_latest_forecast():
    """Read and normalize the latest production forecast."""

    data = read_csv_file(FORECAST_PATH)

    if data.empty:
        raise ValueError("The forecast CSV file is empty.")

    date_column = find_column(
        data,
        ["forecast_date", "date", "target_date"]
    )

    demand_column = find_column(
        data,
        [
            "predicted_demand_mw",
            "predicted_power_demand_mw",
            "predicted_power_demand",
            "predicted_demand",
            "forecast_demand",
            "forecast",
            "power_demand",
            "prediction"
        ]
    )

    model_column = find_column(
        data,
        ["model", "model_name"]
    )

    alpha_column = find_column(
        data,
        ["model_alpha", "alpha"]
    )

    if demand_column is None:
        raise ValueError(
            "Could not identify the predicted demand column. "
            f"Available columns: {data.columns.tolist()}"
        )

    latest = data.iloc[-1]

    predicted_demand = safe_float(latest[demand_column])

    if predicted_demand is None:
        raise ValueError("Predicted demand is not a valid number.")

    result = {
        "forecast_date": (
            str(latest[date_column])
            if date_column is not None
            else "Date unavailable"
        ),
        "predicted_demand_mw": predicted_demand,
        "model": (
            str(latest[model_column])
            if model_column is not None
            else "Unknown"
        ),
        "model_alpha": (
            safe_float(latest[alpha_column])
            if alpha_column is not None
            else None
        )
    }

    return result


# ==================================================
# LATEST RISK ADVISORY
# ==================================================

def get_latest_risk():
    """Read and normalize the latest demand-risk assessment."""

    data = read_csv_file(RISK_PATH)

    if data.empty:
        raise ValueError("The risk advisory CSV file is empty.")

    # Identify the required CSV columns.
    date_column = find_column(
        data,
        ["forecast_date", "date", "target_date"]
    )

    risk_column = find_column(
        data,
        ["risk_level", "risk"]
    )

    category_column = find_column(
        data,
        ["risk_category", "risk_label", "category"]
    )

    demand_column = find_column(
        data,
        [
            "predicted_demand_mw",
            "predicted_power_demand_mw",
            "predicted_demand",
            "predicted_power_demand",
            "forecast_demand"
        ]
    )

    # IMPORTANT: These names match your actual CSV.
    high_column = find_column(
        data,
        [
            "high_demand_threshold_mw",
            "high_threshold_mw",
            "high_threshold",
            "high_demand_threshold"
        ]
    )

    critical_column = find_column(
        data,
        [
            "critical_threshold_mw",
            "critical_demand_threshold_mw",
            "critical_threshold",
            "critical_demand_threshold"
        ]
    )

    advisory_column = find_column(
        data,
        [
            "advisory",
            "recommendation",
            "recommendations",
            "action"
        ]
    )

    if demand_column is None:
        raise ValueError(
            "Could not identify predicted demand in risk CSV. "
            f"Available columns: {data.columns.tolist()}"
        )

    if high_column is None:
        raise ValueError(
            "Could not identify high-demand threshold. "
            f"Available columns: {data.columns.tolist()}"
        )

    if critical_column is None:
        raise ValueError(
            "Could not identify critical threshold. "
            f"Available columns: {data.columns.tolist()}"
        )

    latest = data.iloc[-1]

    predicted_demand = safe_float(latest[demand_column])
    high_threshold = safe_float(latest[high_column])
    critical_threshold = safe_float(latest[critical_column])

    if predicted_demand is None:
        raise ValueError("Invalid predicted demand in risk CSV.")

    if high_threshold is None:
        raise ValueError("Invalid high-demand threshold in risk CSV.")

    if critical_threshold is None:
        raise ValueError("Invalid critical threshold in risk CSV.")

    risk_value = (
        str(latest[risk_column])
        if risk_column is not None
        else "Unavailable"
    )

    category_value = (
        str(latest[category_column])
        if category_column is not None
        else risk_value
    )

    advisory_value = (
        str(latest[advisory_column])
        if advisory_column is not None
        else "No advisory text is available."
    )

    result = {
        "forecast_date": (
            str(latest[date_column])
            if date_column is not None
            else "Date unavailable"
        ),
        "risk_level": risk_value,
        "risk_category": category_value,
        "predicted_demand_mw": predicted_demand,
        "high_threshold_mw": high_threshold,
        "critical_threshold_mw": critical_threshold,
        "advisory": advisory_value
    }

    return result


# ==================================================
# FRONTEND ROUTE
# ==================================================

@app.route("/")
def home():
    return render_template("index.html")


# ==================================================
# API: HEALTH CHECK
# ==================================================

@app.route("/api/health")
def health():

    return jsonify({
        "status": "success",
        "message": "Smart Energy Forecasting API is running."
    })


# ==================================================
# API: DASHBOARD SUMMARY
# ==================================================

@app.route("/api/dashboard/summary")
def dashboard_summary():

    try:
        data = read_csv_file(CLEANED_DATA_PATH)

        if data.empty:
            return jsonify({
                "error": "Historical dataset is empty."
            }), 500

        date_column = find_column(
            data,
            ["DATE", "date"]
        )

        demand_column = find_column(
            data,
            ["POWER_DEMAND", "power_demand"]
        )

        if date_column is None or demand_column is None:
            return jsonify({
                "error": "DATE or POWER_DEMAND column is missing."
            }), 500

        data[date_column] = pd.to_datetime(
            data[date_column],
            errors="coerce"
        )

        data[demand_column] = pd.to_numeric(
            data[demand_column],
            errors="coerce"
        )

        data = data.dropna(
            subset=[date_column, demand_column]
        )

        if data.empty:
            return jsonify({
                "error": "No valid historical records found."
            }), 500

        data = data.sort_values(date_column)

        latest = data.iloc[-1]

        return jsonify({
            "total_records": int(len(data)),
            "average_demand_mw": round(
                float(data[demand_column].mean()), 2
            ),
            "maximum_demand_mw": round(
                float(data[demand_column].max()), 2
            ),
            "latest_demand_mw": round(
                float(latest[demand_column]), 2
            ),
            "latest_date": latest[date_column].strftime("%Y-%m-%d")
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# ==================================================
# API: HISTORICAL DEMAND
# ==================================================

@app.route("/api/dashboard/demand-history")
def demand_history():

    try:
        data = read_csv_file(CLEANED_DATA_PATH)

        date_column = find_column(
            data,
            ["DATE", "date"]
        )

        demand_column = find_column(
            data,
            ["POWER_DEMAND", "power_demand"]
        )

        if date_column is None or demand_column is None:
            return jsonify({
                "error": "DATE or POWER_DEMAND column is missing."
            }), 500

        data[date_column] = pd.to_datetime(
            data[date_column],
            errors="coerce"
        )

        data[demand_column] = pd.to_numeric(
            data[demand_column],
            errors="coerce"
        )

        data = data.dropna(
            subset=[date_column, demand_column]
        )

        # Optional date filters.
        start_date = request.args.get("start")
        end_date = request.args.get("end")

        if start_date:
            start = pd.to_datetime(start_date, errors="coerce")

            if pd.isna(start):
                return jsonify({
                    "error": "Invalid start date."
                }), 400

            data = data[data[date_column] >= start]

        if end_date:
            end = pd.to_datetime(end_date, errors="coerce")

            if pd.isna(end):
                return jsonify({
                    "error": "Invalid end date."
                }), 400

            data = data[data[date_column] <= end]

        data = data.sort_values(date_column)

        records = [
            {
                "date": row[date_column].strftime("%Y-%m-%d"),
                "demand_mw": round(float(row[demand_column]), 2)
            }
            for _, row in data.iterrows()
        ]

        return jsonify({
            "records": records,
            "total_records": len(records)
        })

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# ==================================================
# API: LATEST FORECAST
# ==================================================

@app.route("/api/forecast/latest")
def forecast_latest():

    try:
        result = get_latest_forecast()

        return jsonify(result)

    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# ==================================================
# API: LATEST RISK ADVISORY
# ==================================================

@app.route("/api/risk/latest")
def risk_latest():

    try:
        result = get_latest_risk()

        return jsonify(result)

    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# ==================================================
# API: WEATHER ANALYTICS
# ==================================================

@app.route("/api/weather/analytics")
def weather_analytics():

    try:
        data = read_csv_file(CLEANED_DATA_PATH)

        if data.empty:
            return jsonify({
                "error": "Weather dataset is empty."
            }), 500

        # Identify the date and demand columns.
        date_column = find_column(data, ["DATE", "date"])

        demand_column = find_column(
            data,
            ["POWER_DEMAND", "power_demand"]
        )

        if date_column is None or demand_column is None:
            return jsonify({
                "error": "DATE or POWER_DEMAND column is missing."
            }), 500

        data[date_column] = pd.to_datetime(
            data[date_column],
            errors="coerce"
        )

        data[demand_column] = pd.to_numeric(
            data[demand_column],
            errors="coerce"
        )

        data = data.dropna(
            subset=[date_column, demand_column]
        ).sort_values(date_column)

        # Weather variables available in your dataset.
        weather_variables = {
            "temp": {
                "label": "Average Temperature",
                "unit": "°C"
            },
            "feelslike": {
                "label": "Feels Like Temperature",
                "unit": "°C"
            },
            "tempmax": {
                "label": "Maximum Temperature",
                "unit": "°C"
            },
            "tempmin": {
                "label": "Minimum Temperature",
                "unit": "°C"
            },
            "humidity": {
                "label": "Humidity",
                "unit": "%"
            },
            "windspeed": {
                "label": "Wind Speed",
                "unit": "Dataset recorded unit"
            },
            "solarradiation": {
                "label": "Solar Radiation",
                "unit": "Dataset recorded unit"
            },
            "precip": {
                "label": "Precipitation",
                "unit": "Dataset recorded unit"
            },
            "cloudcover": {
                "label": "Cloud Cover",
                "unit": "%"
            },
            "uvindex": {
                "label": "UV Index",
                "unit": "Index"
            }
        }

        analytics = {}

        # --------------------------------------------------
        # WEATHER STATISTICS AND DEMAND CORRELATIONS
        # --------------------------------------------------

        for column, details in weather_variables.items():

            actual_column = find_column(data, [column])

            if actual_column is None:
                continue

            pair = data[
                [date_column, demand_column, actual_column]
            ].copy()

            pair[actual_column] = pd.to_numeric(
                pair[actual_column],
                errors="coerce"
            )

            pair = pair.dropna(
                subset=[actual_column, demand_column]
            )

            if pair.empty:
                continue

            correlation = pair[actual_column].corr(
                pair[demand_column]
            )

            analytics[column] = {
                "label": details["label"],
                "unit": details["unit"],
                "mean": safe_float(pair[actual_column].mean()),
                "minimum": safe_float(pair[actual_column].min()),
                "maximum": safe_float(pair[actual_column].max()),
                "correlation_with_demand": (
                    safe_float(correlation)
                    if pd.notna(correlation)
                    else None
                ),
                "records": [
                    {
                        "date": row[date_column].strftime("%Y-%m-%d"),
                        "weather_value": round(
                            float(row[actual_column]), 2
                        ),
                        "demand_mw": round(
                            float(row[demand_column]), 2
                        )
                    }
                    for _, row in pair.iterrows()
                ]
            }

        # --------------------------------------------------
        # MONTHLY WEATHER AND DEMAND AVERAGES
        # --------------------------------------------------

        monthly_data = data.copy()

        monthly_data["MONTH"] = (
            monthly_data[date_column].dt.month
        )

        monthly_data["MONTH_NAME"] = (
            monthly_data[date_column].dt.strftime("%b")
        )

        monthly_columns = [
            column
            for column in [
                "temp",
                "feelslike",
                "humidity",
                "precip",
                "solarradiation",
                "tempmax",
                "tempmin",
                "uvindex",
                "windspeed",
                "cloudcover",
                "POWER_DEMAND"
            ]
            if find_column(monthly_data, [column]) is not None
        ]

        # Convert selected columns to numeric.
        for column in monthly_columns:
            actual_column = find_column(
                monthly_data,
                [column]
            )

            monthly_data[actual_column] = pd.to_numeric(
                monthly_data[actual_column],
                errors="coerce"
            )

        monthly_averages = (
            monthly_data
            .groupby(["MONTH", "MONTH_NAME"])[monthly_columns]
            .mean()
            .reset_index()
            .sort_values("MONTH")
        )

        monthly_records = []

        for _, row in monthly_averages.iterrows():

            monthly_records.append({
                "month": int(row["MONTH"]),
                "month_name": str(row["MONTH_NAME"]),
                **{
                    column: safe_float(row[column])
                    for column in monthly_columns
                }
            })

        # --------------------------------------------------
        # API RESPONSE
        # --------------------------------------------------

        return jsonify({
            "status": "success",
            "dataset": "Delhi Daily Electricity Demand and Weather",
            "total_records": int(len(data)),
            "date_range": {
                "start": data[date_column].min().strftime("%Y-%m-%d"),
                "end": data[date_column].max().strftime("%Y-%m-%d")
            },
            "demand_mean_mw": safe_float(
                data[demand_column].mean()
            ),
            "weather_variables": analytics,
            "monthly_averages": monthly_records
        })

    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# ==================================================
# API: MULTIPLE DATA-DRIVEN ENERGY RECOMMENDATIONS
# ==================================================

def build_energy_recommendations():
    """
    Generate multiple recommendations using actual historical
    electricity demand, weather, forecast and risk information.
    """

    data = read_csv_file(CLEANED_DATA_PATH)

    date_column = find_column(data, ["DATE", "date"])
    demand_column = find_column(
        data, ["POWER_DEMAND", "power_demand"]
    )

    if date_column is None or demand_column is None:
        raise ValueError(
            "DATE or POWER_DEMAND column is missing."
        )

    data[date_column] = pd.to_datetime(
        data[date_column], errors="coerce"
    )

    data[demand_column] = pd.to_numeric(
        data[demand_column], errors="coerce"
    )

    data = data.dropna(
        subset=[date_column, demand_column]
    ).sort_values(date_column)

    if data.empty:
        raise ValueError("No valid historical data available.")

    demand = data[demand_column]

    average_demand = float(demand.mean())
    maximum_demand = float(demand.max())
    minimum_demand = float(demand.min())

    # Load forecast and risk information.
    forecast = get_latest_forecast()
    risk = get_latest_risk()

    predicted = forecast.get("predicted_demand_mw")

    if predicted is None:
        predicted = risk.get("predicted_demand_mw")

    predicted = safe_float(predicted)

    high_threshold = safe_float(
        risk.get("high_threshold_mw")
    )

    critical_threshold = safe_float(
        risk.get("critical_threshold_mw")
    )

    recommendations = []

    def add_recommendation(
        category,
        priority,
        title,
        message,
        reason,
        metric=None
    ):
        recommendations.append({
            "id": len(recommendations) + 1,
            "category": category,
            "priority": priority,
            "title": title,
            "message": message,
            "reason": reason,
            "metric": metric
        })

    # --------------------------------------------------
    # 1. DEMAND RISK RECOMMENDATIONS
    # --------------------------------------------------

    if predicted is not None:

        if (
            critical_threshold is not None
            and predicted >= critical_threshold
        ):
            add_recommendation(
                "Demand Risk",
                "Critical",
                "Prepare a high-demand response plan",
                "The predicted demand has reached or exceeded "
                "the historical critical-demand threshold. "
                "Review demand-management plans and increase monitoring.",
                "The prediction is being compared with the "
                "critical threshold in the risk dataset.",
                f"Predicted: {predicted:.2f} MW"
            )

        elif (
            high_threshold is not None
            and predicted >= high_threshold
        ):
            add_recommendation(
                "Demand Risk",
                "High",
                "Increase demand monitoring",
                "Predicted demand has reached the historical "
                "high-demand threshold. Review expected demand "
                "and prepare appropriate planning measures.",
                "The prediction is above the historical "
                "high-demand threshold.",
                f"Predicted: {predicted:.2f} MW"
            )

        else:
            add_recommendation(
                "Demand Risk",
                "Normal",
                "Continue routine demand monitoring",
                "Predicted demand is within the normal historical "
                "range. Continue routine monitoring and planned "
                "energy operations.",
                "Predicted demand is below the historical "
                "high-demand threshold.",
                f"Predicted: {predicted:.2f} MW"
            )

    else:
        add_recommendation(
            "Demand Risk",
            "Information",
            "Forecast unavailable",
            "A valid forecast could not be obtained. "
            "Use historical demand information for planning.",
            "The forecast value is missing or invalid."
        )

    # --------------------------------------------------
    # 2. HISTORICAL PEAK DEMAND
    # --------------------------------------------------

    peak_row = data.loc[demand.idxmax()]

    peak_date = peak_row[date_column].strftime("%Y-%m-%d")

    add_recommendation(
        "Historical Analysis",
        "Planning",
        "Prepare for historical peak-demand periods",
        "Review historical peak-demand periods when preparing "
        "future energy-management plans.",
        "This recommendation uses the highest recorded "
        "electricity demand in the dataset.",
        f"Maximum: {maximum_demand:.2f} MW on {peak_date}"
    )

    # --------------------------------------------------
    # 3. WEEKDAY DEMAND ANALYSIS
    # --------------------------------------------------

    weekday_data = data.copy()

    weekday_data["WEEKDAY"] = (
        weekday_data[date_column].dt.day_name()
    )

    weekday_average = (
        weekday_data.groupby("WEEKDAY")[demand_column].mean()
    )

    if not weekday_average.empty:

        highest_weekday = weekday_average.idxmax()

        weekday_value = float(
            weekday_average.max()
        )

        add_recommendation(
            "Weekly Pattern",
            "Planning",
            "Plan using weekday demand patterns",
            f"{highest_weekday} has the highest average "
            "electricity demand in the historical dataset. "
            "Consider this pattern during weekly planning.",
            "Based on average historical demand grouped by weekday.",
            f"{highest_weekday}: {weekday_value:.2f} MW"
        )

    # --------------------------------------------------
    # 4. MONTHLY DEMAND ANALYSIS
    # --------------------------------------------------

    monthly_data = data.copy()

    monthly_data["MONTH"] = (
        monthly_data[date_column].dt.month
    )

    monthly_average = (
        monthly_data.groupby("MONTH")[demand_column].mean()
    )

    if not monthly_average.empty:

        highest_month = int(monthly_average.idxmax())

        month_name = pd.Timestamp(
            year=2000,
            month=highest_month,
            day=1
        ).strftime("%B")

        month_value = float(monthly_average.max())

        add_recommendation(
            "Seasonal Analysis",
            "Planning",
            "Review higher-demand months",
            f"{month_name} has the highest average demand "
            "among the calendar months represented in the dataset. "
            "Consider this pattern in energy planning.",
            "Based on historical monthly average electricity demand.",
            f"{month_name}: {month_value:.2f} MW"
        )

    # --------------------------------------------------
    # 5. WEATHER AND ELECTRICITY DEMAND
    # --------------------------------------------------

    weather_variables = [
        ("temp", "Temperature"),
        ("feelslike", "Feels-like temperature"),
        ("tempmax", "Maximum temperature"),
        ("tempmin", "Minimum temperature"),
        ("humidity", "Humidity"),
        ("windspeed", "Wind speed"),
        ("solarradiation", "Solar radiation"),
        ("precip", "Precipitation"),
        ("cloudcover", "Cloud cover"),
        ("uvindex", "UV index")
    ]

    correlations = []

    for column_name, label in weather_variables:

        weather_column = find_column(
            data, [column_name]
        )

        if weather_column is None:
            continue

        weather_data = data[
            [demand_column, weather_column]
        ].copy()

        weather_data[weather_column] = pd.to_numeric(
            weather_data[weather_column],
            errors="coerce"
        )

        weather_data = weather_data.dropna()

        if len(weather_data) < 10:
            continue

        correlation = weather_data[
            demand_column
        ].corr(weather_data[weather_column])

        if pd.notna(correlation):

            correlations.append({
                "name": label,
                "correlation": float(correlation),
                "records": len(weather_data)
            })

    if correlations:

        strongest = max(
            correlations,
            key=lambda item: abs(item["correlation"])
        )

        add_recommendation(
            "Weather Analysis",
            "Information",
            "Monitor weather-demand relationships",
            f"{strongest['name']} has the strongest absolute "
            "linear correlation with electricity demand among "
            "the available weather variables. Review this "
            "relationship during historical analysis.",
            "Correlation indicates statistical association, "
            "not proof that weather caused demand changes.",
            f"Correlation: {strongest['correlation']:.3f}"
        )

    # --------------------------------------------------
    # 6. FORECAST VS HISTORICAL AVERAGE
    # --------------------------------------------------

    if predicted is not None:

        difference = predicted - average_demand

        if difference > 0:
            comparison = (
                f"{difference:.2f} MW above the historical average"
            )
        elif difference < 0:
            comparison = (
                f"{abs(difference):.2f} MW below the historical average"
            )
        else:
            comparison = "equal to the historical average"

        add_recommendation(
            "Demand Comparison",
            "Information",
            "Compare forecast with historical average",
            f"The predicted demand is {comparison}. "
            "Use this comparison as additional planning context.",
            "Compares the forecast with the average of valid "
            "historical demand observations.",
            f"Historical average: {average_demand:.2f} MW"
        )

    # --------------------------------------------------
    # 7. MODEL ACCURACY AWARENESS
    # --------------------------------------------------

    try:

        comparison_data = read_csv_file(
            LINEAR_COMPARISON_PATH
        )

        model_column = find_column(
            comparison_data, ["model"]
        )

        mae_column = find_column(
            comparison_data, ["mae"]
        )

        if model_column is not None and mae_column is not None:

            ridge_data = comparison_data[
                comparison_data[model_column]
                .astype(str)
                .str.strip()
                .str.lower()
                == "ridge regression"
            ]

            if not ridge_data.empty:

                ridge_mae = safe_float(
                    ridge_data.iloc[0][mae_column]
                )

                if ridge_mae is not None:

                    add_recommendation(
                        "Model Awareness",
                        "Information",
                        "Consider forecast prediction error",
                        "A forecast is an estimate, not an exact "
                        "future measurement. Consider the model's "
                        "historical test error when interpreting it.",
                        "Based on Ridge Regression's existing "
                        "chronological holdout evaluation.",
                        f"Ridge MAE: {ridge_mae:.2f} MW"
                    )

    except Exception:
        pass

    # --------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------

    return {
        "status": "success",
        "dataset": "Delhi Daily Electricity Demand and Weather",
        "total_records": int(len(data)),

        "date_range": {
            "start": data[date_column].min().strftime("%Y-%m-%d"),
            "end": data[date_column].max().strftime("%Y-%m-%d")
        },

        "summary": {
            "average_demand_mw": round(average_demand, 2),
            "maximum_demand_mw": round(maximum_demand, 2),
            "minimum_demand_mw": round(minimum_demand, 2),
            "predicted_demand_mw": predicted,
            "high_threshold_mw": high_threshold,
            "critical_threshold_mw": critical_threshold,
            "risk_level": risk.get("risk_level", "Unavailable")
        },

        "recommendation_count": len(recommendations),
        "recommendations": recommendations,

        "disclaimer": (
            "These recommendations are rule-based planning "
            "suggestions derived from historical data. The dataset "
            "ends on 2024-09-18. They are not live grid instructions, "
            "official safety limits, automated equipment controls, "
            "or validated energy-saving guarantees."
        )
    }


@app.route("/api/advisory/recommendations")
def advisory_recommendations():

    try:
        result = build_energy_recommendations()
        return jsonify(result)

    except FileNotFoundError as error:
        return jsonify({
            "status": "error",
            "error": str(error)
        }), 404

    except Exception as error:
        return jsonify({
            "status": "error",
            "error": str(error)
        }), 500

# ==================================================
# API: MODEL INSIGHTS
# ==================================================

@app.route("/api/model/insights")
def model_insights():

    try:

        # --------------------------------------------------
        # LOAD MODEL COMPARISON FILES
        # --------------------------------------------------

        linear_data = read_csv_file(
            LINEAR_COMPARISON_PATH
        )

        advanced_data = read_csv_file(
            ADVANCED_COMPARISON_PATH
        )

        base_data = read_csv_file(
            BASE_COMPARISON_PATH
        )

        model_comparison = []

        def add_comparison_rows(data, source, skip_models=None):

            skip_models = skip_models or []

            model_column = find_column(data, ["model"])
            mae_column = find_column(data, ["mae"])
            rmse_column = find_column(data, ["rmse"])
            r2_column = find_column(data, ["r2"])

            if not all([
                model_column,
                mae_column,
                rmse_column,
                r2_column
            ]):
                raise ValueError(
                    f"Invalid model comparison columns in {source}"
                )

            for _, row in data.iterrows():

                model_name = str(row[model_column]).strip()

                if model_name.lower() in [
                    name.lower() for name in skip_models
                ]:
                    continue

                model_comparison.append({
                    "model": model_name,
                    "mae": safe_float(row[mae_column]),
                    "rmse": safe_float(row[rmse_column]),
                    "r2": safe_float(row[r2_column]),
                    "source": source
                })

        # Linear and baseline models.
        add_comparison_rows(
            linear_data,
            "Linear model comparison"
        )

        # Advanced tree models, avoiding duplicate Naive Baseline.
        add_comparison_rows(
            advanced_data,
            "Advanced model comparison",
            skip_models=["Naive Baseline"]
        )

        # Add the MLP result from the initial experiment.
        mlp_rows = base_data[
            base_data["Model"].astype(str)
            .str.contains("MLP", case=False, na=False)
        ]

        add_comparison_rows(
            mlp_rows,
            "Initial neural network experiment"
        )

        # --------------------------------------------------
        # SELECTED RIDGE MODEL METRICS
        # --------------------------------------------------

        ridge_row = next(
            (
                item for item in model_comparison
                if item["model"].strip().lower()
                == "ridge regression"
            ),
            None
        )

        if ridge_row is None:
            raise ValueError(
                "Ridge Regression results were not found."
            )

        # --------------------------------------------------
        # LOAD CROSS-VALIDATION RESULTS
        # --------------------------------------------------

        linear_cv = read_csv_file(LINEAR_CV_PATH)
        advanced_cv = read_csv_file(ADVANCED_CV_PATH)

        cv_results = []

        for dataframe, experiment in [
            (linear_cv, "Linear model cross-validation"),
            (advanced_cv, "Advanced model cross-validation")
        ]:

            model_column = find_column(
                dataframe,
                ["model"]
            )

            score_column = find_column(
                dataframe,
                ["cv_rmse"]
            )

            if model_column is None or score_column is None:
                raise ValueError(
                    f"Invalid cross-validation file: {experiment}"
                )

            for _, row in dataframe.iterrows():

                cv_results.append({
                    "model": str(row[model_column]),
                    "cv_rmse": safe_float(row[score_column]),
                    "experiment": experiment
                })

        # --------------------------------------------------
        # LOAD ACTUAL VS PREDICTED DATA
        # --------------------------------------------------

        predictions = read_csv_file(
            LINEAR_PREDICTIONS_PATH
        )

        date_column = find_column(
            predictions,
            ["date"]
        )

        actual_column = find_column(
            predictions,
            ["actual_demand"]
        )

        ridge_prediction_column = find_column(
            predictions,
            ["ridge_prediction"]
        )

        naive_prediction_column = find_column(
            predictions,
            ["naive_prediction"]
        )

        if not all([
            date_column,
            actual_column,
            ridge_prediction_column,
            naive_prediction_column
        ]):
            raise ValueError(
                "Required prediction columns are missing."
            )

        predictions[date_column] = pd.to_datetime(
            predictions[date_column],
            errors="coerce"
        )

        for column in [
            actual_column,
            ridge_prediction_column,
            naive_prediction_column
        ]:
            predictions[column] = pd.to_numeric(
                predictions[column],
                errors="coerce"
            )

        predictions = predictions.dropna(
            subset=[
                date_column,
                actual_column,
                ridge_prediction_column,
                naive_prediction_column
            ]
        ).sort_values(date_column)

        if predictions.empty:
            raise ValueError(
                "No valid prediction records were found."
            )

        prediction_records = []

        for _, row in predictions.iterrows():

            actual = float(row[actual_column])
            ridge_prediction = float(
                row[ridge_prediction_column]
            )

            prediction_records.append({
                "date": row[date_column].strftime("%Y-%m-%d"),
                "actual_demand_mw": round(actual, 2),
                "ridge_prediction_mw": round(
                    ridge_prediction, 2
                ),
                "naive_prediction_mw": round(
                    float(row[naive_prediction_column]), 2
                ),
                "ridge_error_mw": round(
                    actual - ridge_prediction, 2
                )
            })

        # --------------------------------------------------
        # FINAL API RESPONSE
        # --------------------------------------------------

        return jsonify({

            "status": "success",

            "selected_model": {
                "name": "Ridge Regression",
                "alpha": 0.1,
                "scaling": "StandardScaler",
                "target": "POWER_DEMAND",
                "unit": "MW"
            },

            "test_metrics": {
                "mae": ridge_row["mae"],
                "rmse": ridge_row["rmse"],
                "r2": ridge_row["r2"]
            },

            "test_period": {
                "start_date": predictions[
                    date_column
                ].min().strftime("%Y-%m-%d"),

                "end_date": predictions[
                    date_column
                ].max().strftime("%Y-%m-%d"),

                "records": int(len(predictions))
            },

            "model_comparison": model_comparison,

            "cross_validation": cv_results,

            "actual_vs_predicted": prediction_records,

            "evaluation_note": (
                "Metrics are from the existing chronological "
                "holdout experiment. Cross-validation and holdout "
                "results are reported separately."
            )

        })

    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# ==================================================
# RUN SERVER
# ==================================================

if __name__ == "__main__":

    print("=" * 55)
    print("AI-POWERED SMART ENERGY FORECASTING PLATFORM")
    print("=" * 55)
    print("Starting Flask server...")
    print("Dashboard: http://127.0.0.1:5000")
    print("API health: http://127.0.0.1:5000/api/health")
    print("Forecast API: http://127.0.0.1:5000/api/forecast/latest")
    print("Risk API: http://127.0.0.1:5000/api/risk/latest")
    print("=" * 55)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
