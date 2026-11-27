
import json
import joblib
import numpy as np
import pandas as pd

from src.utils.config import (
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    MODEL_DIR,
    OUTPUT_DIR,
    TARGET_COLUMN,
    DATE_COLUMN
)


def build_next_day_features():

    # Load cleaned historical data
    data_path = PROCESSED_DATA_DIR / "cleaned_daily_data.csv"
    df = pd.read_csv(data_path)

    df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN])
    df = df.sort_values(DATE_COLUMN).drop_duplicates(DATE_COLUMN)

    # Create a complete calendar, including the forecast date
    last_date = df[DATE_COLUMN].max()
    forecast_date = last_date + pd.Timedelta(days=1)

    df = df.set_index(DATE_COLUMN)

    calendar = pd.date_range(
        start=df.index.min(),
        end=forecast_date,
        freq="D"
    )

    daily = df.reindex(calendar)

    # Demand history
    demand = daily[TARGET_COLUMN]

    features = pd.DataFrame(index=calendar)

    # Demand lag features
    for lag in [1, 2, 3, 7, 14]:
        features[f"DEMAND_LAG_{lag}"] = demand.shift(lag)

    # Demand rolling statistics
    features["DEMAND_ROLLING_MEAN_7"] = (
        demand.shift(1).rolling(7).mean()
    )

    features["DEMAND_ROLLING_MEAN_14"] = (
        demand.shift(1).rolling(14).mean()
    )

    features["DEMAND_ROLLING_STD_7"] = (
        demand.shift(1).rolling(7).std()
    )

    # Map historical weather columns, ignoring capitalization
    column_lookup = {
        str(col).lower(): col for col in daily.columns
    }

    weather_variables = [
        "temp",
        "humidity",
        "precip",
        "windspeed",
        "solarradiation"
    ]

    for variable in weather_variables:

        if variable not in column_lookup:
            raise ValueError(
                f"Weather column '{variable}' not found. "
                f"Available columns: {list(daily.columns)}"
            )

        actual_column = column_lookup[variable]
        weather = daily[actual_column]

        features[f"{variable.upper()}_LAG_1"] = weather.shift(1)

        features[f"{variable.upper()}_ROLLING_MEAN_3"] = (
            weather.shift(1).rolling(3).mean()
        )

    # Calendar features for each date
    dates = pd.Series(calendar, index=calendar)

    features["MONTH"] = dates.dt.month
    features["DAY_OF_WEEK"] = dates.dt.day_of_week
    features["DAY_OF_YEAR"] = dates.dt.day_of_year
    features["IS_WEEKEND"] = (
        dates.dt.day_of_week >= 5
    ).astype(int)

    # Cyclical calendar encoding
    features["MONTH_SIN"] = np.sin(
        2 * np.pi * dates.dt.month / 12
    )

    features["MONTH_COS"] = np.cos(
        2 * np.pi * dates.dt.month / 12
    )

    features["WEEKDAY_SIN"] = np.sin(
        2 * np.pi * dates.dt.day_of_week / 7
    )

    features["WEEKDAY_COS"] = np.cos(
        2 * np.pi * dates.dt.day_of_week / 7
    )

    features["DAY_OF_YEAR_SIN"] = np.sin(
        2 * np.pi * dates.dt.day_of_year / 365
    )

    features["DAY_OF_YEAR_COS"] = np.cos(
        2 * np.pi * dates.dt.day_of_year / 365
    )

    return forecast_date, features.loc[[forecast_date]]


def generate_forecast():

    print("=" * 65)
    print("NEXT-DAY ELECTRICITY DEMAND FORECAST")
    print("=" * 65)

    # Load production model
    model = joblib.load(
        MODEL_DIR / "production_model.joblib"
    )

    with open(
        MODEL_DIR / "production_features.json",
        "r",
        encoding="utf-8"
    ) as file:
        feature_columns = json.load(file)

    # Generate next-day features
    forecast_date, forecast_features = build_next_day_features()

    # Match the exact feature order used during training
    missing_features = [
        col for col in feature_columns
        if col not in forecast_features.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing required model features: {missing_features}"
        )

    X_forecast = forecast_features[feature_columns].copy()

    # Check missing values
    if X_forecast.isnull().any().any():
        missing = X_forecast.columns[
            X_forecast.isnull().any()
        ].tolist()

        raise ValueError(
            "Forecast cannot be generated because historical "
            f"features are unavailable: {missing}"
        )

    # Generate prediction
    prediction = float(model.predict(X_forecast)[0])

    if prediction <= 0:
        raise ValueError(
            f"Invalid non-positive prediction: {prediction}"
        )

    # Save forecast
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    forecast_result = pd.DataFrame([{
        "FORECAST_DATE": forecast_date.strftime("%Y-%m-%d"),
        "PREDICTED_POWER_DEMAND_MW": round(prediction, 2),
        "MODEL": "Ridge Regression",
        "MODEL_ALPHA": 0.1
    }])

    output_path = OUTPUT_DIR / "predictions" / "next_day_forecast.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    forecast_result.to_csv(output_path, index=False)

    # Display results
    print("\nFORECAST GENERATED SUCCESSFULLY")
    print("-" * 65)
    print("Forecast date:", forecast_date.date())
    print("Predicted peak demand:", round(prediction, 2), "MW")
    print("Model: Ridge Regression")
    print("Features used:", len(feature_columns))
    print("Future weather data used: No")
    print("\nSaved forecast:", output_path)
    print("=" * 65)

    return forecast_result


if __name__ == "__main__":
    generate_forecast()
