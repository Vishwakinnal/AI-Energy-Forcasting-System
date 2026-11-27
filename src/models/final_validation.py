
import pandas as pd
import numpy as np

from sklearn.metrics import mean_absolute_error, mean_squared_error

from src.utils.config import OUTPUT_DIR


PREDICTION_PATH = (
    OUTPUT_DIR / "predictions" / "linear_test_predictions.csv"
)


def validate_final_models():

    print("\n" + "=" * 65)
    print("FINAL FORECAST MODEL VALIDATION")
    print("=" * 65)

    df = pd.read_csv(PREDICTION_PATH)
    df["DATE"] = pd.to_datetime(df["DATE"])

    # Prediction errors
    df["RIDGE_ERROR"] = (
        df["ACTUAL_DEMAND"] - df["RIDGE_PREDICTION"]
    )

    df["NAIVE_ERROR"] = (
        df["ACTUAL_DEMAND"] - df["NAIVE_PREDICTION"]
    )

    df["RIDGE_ABS_ERROR"] = df["RIDGE_ERROR"].abs()
    df["NAIVE_ABS_ERROR"] = df["NAIVE_ERROR"].abs()

    df["MONTH"] = df["DATE"].dt.month_name()

    # High demand threshold based on training target only
    # Recreate threshold from the training portion of feature data
    feature_path = (
        OUTPUT_DIR.parent / "data" / "processed" /
        "feature_dataset.csv"
    )

    features = pd.read_csv(feature_path)

    split_index = int(len(features) * 0.80)

    threshold = features["POWER_DEMAND"].iloc[
        :split_index
    ].quantile(0.90)

    df["DEMAND_CATEGORY"] = np.where(
        df["ACTUAL_DEMAND"] >= threshold,
        "High Demand",
        "Normal Demand"
    )

    print("\n1. OVERALL PERFORMANCE")
    print("-" * 45)

    for name, column in [
        ("Ridge", "RIDGE_PREDICTION"),
        ("Naive", "NAIVE_PREDICTION")
    ]:

        mae = mean_absolute_error(
            df["ACTUAL_DEMAND"],
            df[column]
        )

        rmse = mean_squared_error(
            df["ACTUAL_DEMAND"],
            df[column]
        ) ** 0.5

        print(name, "| MAE:", round(mae, 3),
              "| RMSE:", round(rmse, 3))

    print("\n2. MONTHLY MAE COMPARISON")
    print("-" * 45)

    monthly = df.groupby("MONTH").agg(
        Ridge_MAE=("RIDGE_ABS_ERROR", "mean"),
        Naive_MAE=("NAIVE_ABS_ERROR", "mean"),
        Records=("DATE", "count")
    )

    print(monthly.round(2).to_string())

    print("\n3. HIGH-DEMAND PERFORMANCE")
    print("-" * 45)

    high_demand = df.groupby("DEMAND_CATEGORY").agg(
        Ridge_MAE=("RIDGE_ABS_ERROR", "mean"),
        Naive_MAE=("NAIVE_ABS_ERROR", "mean"),
        Records=("DATE", "count")
    )

    print(high_demand.round(2).to_string())

    print("\n4. ERROR BIAS")
    print("-" * 45)

    print(
        "Ridge mean error:",
        round(df["RIDGE_ERROR"].mean(), 3)
    )

    print(
        "Naive mean error:",
        round(df["NAIVE_ERROR"].mean(), 3)
    )

    print("\n5. RIDGE IMPROVEMENT")
    print("-" * 45)

    ridge_mae = df["RIDGE_ABS_ERROR"].mean()
    naive_mae = df["NAIVE_ABS_ERROR"].mean()

    improvement = (
        (naive_mae - ridge_mae) / naive_mae
    ) * 100

    print("MAE improvement:", round(improvement, 2), "%")

    print("\n" + "=" * 65)
    print("FINAL VALIDATION COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    validate_final_models()
