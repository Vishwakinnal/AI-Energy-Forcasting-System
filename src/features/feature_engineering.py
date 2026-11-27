
import pandas as pd
import numpy as np

from src.utils.config import PROCESSED_DATA_DIR, OUTPUT_DIR


INPUT_PATH = PROCESSED_DATA_DIR / "cleaned_daily_data.csv"
OUTPUT_PATH = PROCESSED_DATA_DIR / "feature_dataset.csv"
REPORT_PATH = OUTPUT_DIR / "feature_engineering_report.txt"


def create_features():

    print("\n" + "=" * 65)
    print("FEATURE ENGINEERING PIPELINE")
    print("=" * 65)

    # 1. Load cleaned data
    df = pd.read_csv(INPUT_PATH)

    df["DATE"] = pd.to_datetime(df["DATE"])
    df = df.sort_values("DATE")

    original_count = len(df)

    # 2. Set date as index and create a complete calendar.
    # Missing dates and excluded zero-demand dates remain missing.
    df = df.set_index("DATE")

    full_calendar = pd.date_range(
        start=df.index.min(),
        end=df.index.max(),
        freq="D"
    )

    df = df.reindex(full_calendar)
    df.index.name = "DATE"

    print("\n1. CALENDAR PREPARATION")
    print("-" * 45)
    print("Calendar days:", len(df))
    print("Observed demand records:", df["POWER_DEMAND"].notna().sum())
    print("Unavailable demand days:", df["POWER_DEMAND"].isna().sum())

    # 3. Historical electricity-demand features
    demand = df["POWER_DEMAND"]

    for lag in [1, 2, 3, 7, 14]:
        df[f"DEMAND_LAG_{lag}"] = demand.shift(lag)

    # Rolling values use only earlier observations
    df["DEMAND_ROLLING_MEAN_7"] = (
        demand.shift(1).rolling(window=7, min_periods=7).mean()
    )

    df["DEMAND_ROLLING_MEAN_14"] = (
        demand.shift(1).rolling(window=14, min_periods=14).mean()
    )

    df["DEMAND_ROLLING_STD_7"] = (
        demand.shift(1).rolling(window=7, min_periods=7).std()
    )

    # 4. Historical weather features
    weather_columns = [
        "temp",
        "humidity",
        "precip",
        "windspeed",
        "solarradiation"
    ]

    available_weather = [
        col for col in weather_columns if col in df.columns
    ]

    for col in available_weather:
        df[f"{col.upper()}_LAG_1"] = df[col].shift(1)

        df[f"{col.upper()}_ROLLING_MEAN_3"] = (
            df[col].shift(1).rolling(window=3, min_periods=3).mean()
        )

    # 5. Calendar features
    dates = pd.Series(df.index, index=df.index)

    df["MONTH"] = dates.dt.month
    df["DAY_OF_WEEK"] = dates.dt.day_of_week
    df["DAY_OF_YEAR"] = dates.dt.day_of_year
    df["IS_WEEKEND"] = (dates.dt.day_of_week >= 5).astype(int)

    # Cyclical encoding for repeating calendar patterns
    df["MONTH_SIN"] = np.sin(2 * np.pi * df["MONTH"] / 12)
    df["MONTH_COS"] = np.cos(2 * np.pi * df["MONTH"] / 12)

    df["WEEKDAY_SIN"] = np.sin(
        2 * np.pi * df["DAY_OF_WEEK"] / 7
    )

    df["WEEKDAY_COS"] = np.cos(
        2 * np.pi * df["DAY_OF_WEEK"] / 7
    )

    df["DAY_OF_YEAR_SIN"] = np.sin(
        2 * np.pi * df["DAY_OF_YEAR"] / 365.25
    )

    df["DAY_OF_YEAR_COS"] = np.cos(
        2 * np.pi * df["DAY_OF_YEAR"] / 365.25
    )

    # 6. Select model features
    feature_columns = [
        "DEMAND_LAG_1",
        "DEMAND_LAG_2",
        "DEMAND_LAG_3",
        "DEMAND_LAG_7",
        "DEMAND_LAG_14",
        "DEMAND_ROLLING_MEAN_7",
        "DEMAND_ROLLING_MEAN_14",
        "DEMAND_ROLLING_STD_7",
        "MONTH",
        "DAY_OF_WEEK",
        "DAY_OF_YEAR",
        "IS_WEEKEND",
        "MONTH_SIN",
        "MONTH_COS",
        "WEEKDAY_SIN",
        "WEEKDAY_COS",
        "DAY_OF_YEAR_SIN",
        "DAY_OF_YEAR_COS"
    ]

    for col in available_weather:
        feature_columns.append(f"{col.upper()}_LAG_1")
        feature_columns.append(f"{col.upper()}_ROLLING_MEAN_3")

    # 7. Build supervised learning dataset
    model_df = df[["POWER_DEMAND"] + feature_columns].copy()

    # Retain only rows with an observed target and complete features
    model_df = model_df.dropna(
        subset=["POWER_DEMAND"] + feature_columns
    )

    model_df = model_df.reset_index()

    # 8. Save feature dataset
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    model_df.to_csv(OUTPUT_PATH, index=False)

    # 9. Save report
    report = f"""
AI-POWERED SMART ENERGY FORECASTING
FEATURE ENGINEERING REPORT
========================================

Original cleaned records: {original_count}
Full calendar days: {len(df)}
Final supervised records: {len(model_df)}

Target:
POWER_DEMAND

Forecast horizon:
One day ahead

Demand lag features:
DEMAND_LAG_1, DEMAND_LAG_2, DEMAND_LAG_3,
DEMAND_LAG_7, DEMAND_LAG_14

Rolling features:
7-day demand mean
14-day demand mean
7-day demand standard deviation

Historical weather variables:
{available_weather}

Weather observations are shifted to use historical information only.

Calendar features:
Month, weekday, day of year, weekend indicator,
cyclical month, weekday and day-of-year encodings.

Total model features: {len(feature_columns)}

Feature columns:
{feature_columns}

Target statistics:
{model_df['POWER_DEMAND'].describe().to_string()}

Missing values in final feature dataset:
{model_df.isna().sum().to_string()}

Output:
{OUTPUT_PATH}

No missing demand or weather values were fabricated.
No future target-day weather observations were used.
"""

    REPORT_PATH.write_text(report, encoding="utf-8")

    # 10. Display summary
    print("\n2. FEATURE SUMMARY")
    print("-" * 45)
    print("Demand lag features: 5")
    print("Demand rolling features: 3")
    print("Historical weather variables:", available_weather)
    print("Calendar features: 10")
    print("Total feature columns:", len(feature_columns))

    print("\n3. FINAL DATASET")
    print("-" * 45)
    print("Final shape:", model_df.shape)
    print("Target records:", len(model_df))
    print("Feature count:", len(feature_columns))

    print("\n4. MISSING VALUE CHECK")
    print("-" * 45)
    print(model_df.isna().sum().to_string())

    print("\n5. DATE RANGE")
    print("-" * 45)
    print("Start:", model_df["DATE"].min())
    print("End:", model_df["DATE"].max())

    print("\nSaved feature dataset:", OUTPUT_PATH)
    print("Saved report:", REPORT_PATH)

    print("\n" + "=" * 65)
    print("FEATURE ENGINEERING COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    create_features()
