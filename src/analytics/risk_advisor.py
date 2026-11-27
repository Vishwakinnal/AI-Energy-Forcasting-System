
import pandas as pd

from src.utils.config import (
    PROCESSED_DATA_DIR,
    OUTPUT_DIR,
    TARGET_COLUMN,
    DATE_COLUMN
)


def classify_demand_risk():

    print("=" * 65)
    print("DEMAND RISK CLASSIFICATION AND ENERGY ADVISORY")
    print("=" * 65)

    # 1. Load historical feature dataset
    data_path = PROCESSED_DATA_DIR / "feature_dataset.csv"
    df = pd.read_csv(data_path)

    df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN])
    df = df.sort_values(DATE_COLUMN).reset_index(drop=True)

    # 2. Use the original chronological training portion
    split_index = int(len(df) * 0.80)
    training_data = df.iloc[:split_index]

    # Calculate thresholds using training data only
    high_threshold = training_data[TARGET_COLUMN].quantile(0.90)
    critical_threshold = training_data[TARGET_COLUMN].quantile(0.95)

    # 3. Load the latest forecast
    forecast_path = (
        OUTPUT_DIR / "predictions" / "next_day_forecast.csv"
    )

    forecast_df = pd.read_csv(forecast_path)

    forecast_date = forecast_df["FORECAST_DATE"].iloc[0]
    predicted_demand = float(
        forecast_df["PREDICTED_POWER_DEMAND_MW"].iloc[0]
    )

    # 4. Classify predicted demand
    if predicted_demand >= critical_threshold:
        risk_category = "CRITICAL DEMAND"
        risk_level = "Critical"
        advisory = (
            "Predicted demand is exceptionally high. "
            "Review available capacity, monitor demand closely, "
            "and consider demand-response measures."
        )

    elif predicted_demand >= high_threshold:
        risk_category = "HIGH DEMAND"
        risk_level = "High"
        advisory = (
            "Predicted demand is high. Review peak-load schedules, "
            "encourage non-essential load shifting, and monitor "
            "system demand."
        )

    else:
        risk_category = "NORMAL DEMAND"
        risk_level = "Normal"
        advisory = (
            "Predicted demand is within the normal historical range. "
            "Continue routine monitoring and planned energy operations."
        )

    # 5. Calculate threshold margins
    high_margin = predicted_demand - high_threshold
    critical_margin = predicted_demand - critical_threshold

    # 6. Display results
    print("\n1. HISTORICAL DEMAND THRESHOLDS")
    print("-" * 65)
    print(f"High-demand threshold (90th percentile): {high_threshold:.2f} MW")
    print(f"Critical threshold (95th percentile): {critical_threshold:.2f} MW")

    print("\n2. FORECAST RESULT")
    print("-" * 65)
    print(f"Forecast date: {forecast_date}")
    print(f"Predicted demand: {predicted_demand:.2f} MW")

    print("\n3. RISK CLASSIFICATION")
    print("-" * 65)
    print(f"Risk category: {risk_category}")
    print(f"Risk level: {risk_level}")

    print("\n4. ENERGY ADVISORY")
    print("-" * 65)
    print(advisory)

    # 7. Save result
    result = pd.DataFrame([{
        "FORECAST_DATE": forecast_date,
        "PREDICTED_DEMAND_MW": round(predicted_demand, 2),
        "HIGH_DEMAND_THRESHOLD_MW": round(high_threshold, 2),
        "CRITICAL_THRESHOLD_MW": round(critical_threshold, 2),
        "RISK_CATEGORY": risk_category,
        "RISK_LEVEL": risk_level,
        "HIGH_THRESHOLD_MARGIN_MW": round(high_margin, 2),
        "CRITICAL_THRESHOLD_MARGIN_MW": round(critical_margin, 2),
        "ADVISORY": advisory
    }])

    output_path = OUTPUT_DIR / "predictions" / "demand_risk_advisory.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output_path, index=False)

    print("\n5. OUTPUT")
    print("-" * 65)
    print(f"Saved: {output_path}")
    print("\nRISK CLASSIFICATION COMPLETED")
    print("=" * 65)

    return result


if __name__ == "__main__":
    classify_demand_risk()
