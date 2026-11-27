
import json
import joblib
import pandas as pd

from src.utils.config import (
    PROCESSED_DATA_DIR,
    MODEL_DIR,
    TARGET_COLUMN,
    DATE_COLUMN
)


def verify_production_model():

    print("=" * 65)
    print("PRODUCTION MODEL VERIFICATION")
    print("=" * 65)

    # 1. Load saved model
    model_path = MODEL_DIR / "production_model.joblib"
    features_path = MODEL_DIR / "production_features.json"
    metadata_path = MODEL_DIR / "production_metadata.json"

    model = joblib.load(model_path)

    with open(features_path, "r", encoding="utf-8") as file:
        feature_columns = json.load(file)

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    print("\n1. MODEL LOADED SUCCESSFULLY")
    print("Algorithm:", metadata["model_name"])
    print("Alpha:", metadata["alpha"])

    # 2. Load historical feature dataset
    df = pd.read_csv(
        PROCESSED_DATA_DIR / "feature_dataset.csv"
    )

    df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN])
    df = df.sort_values(DATE_COLUMN).reset_index(drop=True)

    # 3. Check required features
    missing_features = [
        col for col in feature_columns
        if col not in df.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing model features: {missing_features}"
        )

    # 4. Select the latest historical record
    latest_row = df.iloc[[-1]]
    X_latest = latest_row[feature_columns]

    if X_latest.isnull().any().any():
        raise ValueError("Missing values in verification input.")

    # 5. Generate a test prediction
    prediction = model.predict(X_latest)[0]

    print("\n2. PREDICTION GENERATED SUCCESSFULLY")
    print("Input date:", latest_row[DATE_COLUMN].iloc[0].date())
    print("Actual historical demand:",
          round(float(latest_row[TARGET_COLUMN].iloc[0]), 2), "MW")
    print("Model prediction:", round(float(prediction), 2), "MW")

    # 6. Basic prediction sanity check
    if prediction <= 0:
        raise ValueError(
            "The model produced a non-positive demand prediction."
        )

    print("\n3. VERIFICATION SUMMARY")
    print("Model file: Available")
    print("Feature file: Available")
    print("Metadata file: Available")
    print("Feature compatibility: Passed")
    print("Prediction generation: Passed")

    print("\nNOTE: This is a technical smoke test using")
    print("a historical row, not an independent accuracy test.")

    print("\nPRODUCTION MODEL VERIFICATION COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    verify_production_model()
