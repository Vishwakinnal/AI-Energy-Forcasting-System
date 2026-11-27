
import json
import joblib
import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge

from src.utils.config import (
    PROCESSED_DATA_DIR,
    MODEL_DIR,
    OUTPUT_DIR,
    TARGET_COLUMN,
    DATE_COLUMN
)


def train_production_model():

    print("=" * 65)
    print("PRODUCTION MODEL TRAINING")
    print("=" * 65)

    # 1. Load engineered dataset
    data_path = PROCESSED_DATA_DIR / "feature_dataset.csv"

    if not data_path.exists():
        raise FileNotFoundError(
            f"Feature dataset not found: {data_path}"
        )

    df = pd.read_csv(data_path)
    df[DATE_COLUMN] = pd.to_datetime(df[DATE_COLUMN])
    df = df.sort_values(DATE_COLUMN).reset_index(drop=True)

    print(f"\nDataset records: {len(df)}")
    print(
        f"Date range: {df[DATE_COLUMN].min().date()} "
        f"to {df[DATE_COLUMN].max().date()}"
    )

    # 2. Separate target and features
    excluded_columns = [DATE_COLUMN, TARGET_COLUMN]

    feature_columns = [
        col for col in df.columns
        if col not in excluded_columns
        and pd.api.types.is_numeric_dtype(df[col])
    ]

    X = df[feature_columns].copy()
    y = df[TARGET_COLUMN].copy()

    # 3. Validate data
    if X.isnull().any().any():
        raise ValueError("Missing values found in model features.")

    if y.isnull().any():
        raise ValueError("Missing values found in target column.")

    if not X.apply(
        lambda column: pd.api.types.is_numeric_dtype(column)
    ).all():
        raise ValueError("Non-numeric model features detected.")

    print(f"Number of features: {len(feature_columns)}")
    print(f"Training records: {len(X)}")

    # 4. Build final Ridge Regression pipeline
    production_model = Pipeline([
        ("scaler", StandardScaler()),
        ("ridge", Ridge(alpha=0.1))
    ])

    # 5. Train on all available historical records
    production_model.fit(X, y)

    # 6. Save production model
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    model_path = MODEL_DIR / "production_model.joblib"
    joblib.dump(production_model, model_path)

    # 7. Save feature names
    feature_path = MODEL_DIR / "production_features.json"

    with open(feature_path, "w", encoding="utf-8") as file:
        json.dump(feature_columns, file, indent=4)

    # 8. Save model metadata
    metadata = {
        "model_name": "Ridge Regression",
        "algorithm": "Ridge",
        "alpha": 0.1,
        "scaling": "StandardScaler",
        "target": TARGET_COLUMN,
        "training_records": int(len(X)),
        "number_of_features": int(len(feature_columns)),
        "training_start_date": str(df[DATE_COLUMN].min().date()),
        "training_end_date": str(df[DATE_COLUMN].max().date()),
        "purpose": "Production forecasting model"
    }

    metadata_path = MODEL_DIR / "production_metadata.json"

    with open(metadata_path, "w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=4)

    # 9. Display completion summary
    print("\nPRODUCTION MODEL TRAINED SUCCESSFULLY")
    print("-" * 65)

    print(f"Algorithm: Ridge Regression")
    print(f"Alpha: 0.1")
    print(f"Training records: {len(X)}")
    print(f"Features: {len(feature_columns)}")

    print("\nSaved files:")
    print(f"Model: {model_path}")
    print(f"Features: {feature_path}")
    print(f"Metadata: {metadata_path}")

    print("\nNote: This model was fitted on all available")
    print("historical records. No new test performance is claimed.")

    print("=" * 65)


if __name__ == "__main__":
    train_production_model()
