
import joblib
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from src.utils.config import (
    MODEL_DIR,
    OUTPUT_DIR
)

PREDICTION_PATH = OUTPUT_DIR / "predictions" / "test_predictions.csv"
FIGURE_DIR = OUTPUT_DIR / "figures"
REPORT_DIR = OUTPUT_DIR / "reports"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")


def evaluate_models():

    print("\n" + "=" * 65)
    print("MODEL EVALUATION AND DIAGNOSTICS")
    print("=" * 65)

    df = pd.read_csv(PREDICTION_PATH)
    df["DATE"] = pd.to_datetime(df["DATE"])

    # 1. Calculate prediction errors
    model_columns = {
        "Naive Baseline": "NAIVE_PREDICTION",
        "MLP Neural Network": "MLP_PREDICTION",
        "Random Forest": "RANDOM_FOREST_PREDICTION"
    }

    for name, column in model_columns.items():
        df[f"{name.upper().replace(' ', '_')}_ERROR"] = (
            df["ACTUAL_DEMAND"] - df[column]
        )

    # 2. Actual vs predicted graph
    plt.figure(figsize=(15, 6))

    plt.plot(
        df["DATE"],
        df["ACTUAL_DEMAND"],
        label="Actual Demand",
        linewidth=2
    )

    plt.plot(
        df["DATE"],
        df["NAIVE_PREDICTION"],
        label="Naive Baseline",
        alpha=0.8
    )

    plt.plot(
        df["DATE"],
        df["MLP_PREDICTION"],
        label="MLP Prediction",
        alpha=0.8
    )

    plt.plot(
        df["DATE"],
        df["RANDOM_FOREST_PREDICTION"],
        label="Random Forest",
        alpha=0.8
    )

    plt.title("Actual vs Predicted Electricity Demand")
    plt.xlabel("Date")
    plt.ylabel("Peak Demand (MW)")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "07_actual_vs_predicted.png",
        dpi=300
    )
    plt.close()

    # 3. Residual distribution
    plt.figure(figsize=(10, 6))

    for name in model_columns:
        error_column = f"{name.upper().replace(' ', '_')}_ERROR"
        sns.kdeplot(
            df[error_column],
            label=name,
            fill=False
        )

    plt.axvline(0, linestyle="--")
    plt.title("Prediction Error Distribution")
    plt.xlabel("Actual Demand - Predicted Demand (MW)")
    plt.ylabel("Density")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "08_error_distribution.png",
        dpi=300
    )
    plt.close()

    # 4. Residuals over time for MLP
    df["MLP_ERROR"] = (
        df["ACTUAL_DEMAND"] - df["MLP_PREDICTION"]
    )

    plt.figure(figsize=(14, 5))
    plt.scatter(
        df["DATE"],
        df["MLP_ERROR"],
        alpha=0.7
    )
    plt.axhline(0, linestyle="--")
    plt.title("MLP Prediction Errors Over Time")
    plt.xlabel("Date")
    plt.ylabel("Prediction Error (MW)")
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "09_mlp_residuals.png",
        dpi=300
    )
    plt.close()

    # 5. Random Forest feature importance
    rf = joblib.load(
        MODEL_DIR / "random_forest_model.joblib"
    )

    feature_columns = joblib.load(
        MODEL_DIR / "feature_columns.joblib"
    )

    importance = pd.DataFrame({
        "Feature": feature_columns,
        "Importance": rf.feature_importances_
    }).sort_values(
        "Importance",
        ascending=False
    )

    plt.figure(figsize=(11, 8))
    sns.barplot(
        data=importance.head(15),
        x="Importance",
        y="Feature"
    )

    plt.title("Top 15 Random Forest Feature Importances")
    plt.xlabel("Importance")
    plt.ylabel("Feature")
    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR / "10_feature_importance.png",
        dpi=300
    )
    plt.close()

    # 6. Save detailed reports
    error_columns = [
        "NAIVE_BASELINE_ERROR",
        "MLP_NEURAL_NETWORK_ERROR",
        "RANDOM_FOREST_ERROR"
    ]

    error_summary = df[error_columns].agg(
        ["mean", "std", "min", "max"]
    ).T

    error_summary.to_csv(
        REPORT_DIR / "prediction_error_summary.csv"
    )

    importance.to_csv(
        REPORT_DIR / "random_forest_feature_importance.csv",
        index=False
    )

    df.to_csv(
        OUTPUT_DIR / "predictions" / "diagnostic_predictions.csv",
        index=False
    )

    print("\n1. ERROR SUMMARY")
    print("-" * 45)
    print(error_summary.round(2).to_string())

    print("\n2. TOP 10 RANDOM FOREST FEATURES")
    print("-" * 45)
    print(importance.head(10).round(4).to_string(index=False))

    print("\n3. GENERATED DIAGNOSTIC FIGURES")
    print("-" * 45)

    for file in sorted(FIGURE_DIR.glob("0*.png")):
        if int(file.name[:2]) >= 7:
            print(file.name)

    print("\n" + "=" * 65)
    print("MODEL DIAGNOSTICS COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    evaluate_models()
