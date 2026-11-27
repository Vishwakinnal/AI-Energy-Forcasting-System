
import joblib
import pandas as pd

from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV, cross_val_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.utils.config import (
    PROCESSED_DATA_DIR,
    MODEL_DIR,
    OUTPUT_DIR
)


DATA_PATH = PROCESSED_DATA_DIR / "feature_dataset.csv"


def calculate_metrics(actual, predicted, name):
    return {
        "Model": name,
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": mean_squared_error(actual, predicted) ** 0.5,
        "R2": r2_score(actual, predicted)
    }


def run_linear_experiments():

    print("\n" + "=" * 65)
    print("LINEAR AND AUTOREGRESSIVE MODEL EXPERIMENTS")
    print("=" * 65)

    # 1. Load data
    df = pd.read_csv(DATA_PATH)
    df["DATE"] = pd.to_datetime(df["DATE"])
    df = df.sort_values("DATE").reset_index(drop=True)

    target = "POWER_DEMAND"

    feature_columns = [
        col for col in df.columns
        if col not in ["DATE", target]
    ]

    X = df[feature_columns].apply(
        pd.to_numeric, errors="coerce"
    )
    y = df[target]

    if X.isna().any().any() or y.isna().any():
        raise ValueError("Missing or invalid modelling values found.")

    # 2. Chronological split
    split_index = int(len(df) * 0.80)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    test_dates = df["DATE"].iloc[split_index:]

    cv = TimeSeriesSplit(n_splits=5)

    print("\n1. DATA PARTITION")
    print("-" * 45)
    print("Training:", len(X_train))
    print("Testing:", len(X_test))

    # 3. Previous-day baseline CV
    baseline_scores = []

    for train_idx, val_idx in cv.split(X_train):
        actual = y_train.iloc[val_idx]
        predicted = X_train.iloc[val_idx]["DEMAND_LAG_1"]

        baseline_scores.append(
            mean_squared_error(actual, predicted) ** 0.5
        )

    baseline_cv = sum(baseline_scores) / len(baseline_scores)

    # 4. Seasonal naive baseline CV
    seasonal_scores = []

    for train_idx, val_idx in cv.split(X_train):
        actual = y_train.iloc[val_idx]
        predicted = X_train.iloc[val_idx]["DEMAND_LAG_7"]

        seasonal_scores.append(
            mean_squared_error(actual, predicted) ** 0.5
        )

    seasonal_cv = sum(seasonal_scores) / len(seasonal_scores)

    print("\n2. BASELINE CROSS-VALIDATION")
    print("-" * 45)
    print("Previous-day baseline:", round(baseline_cv, 3))
    print("Seven-day seasonal baseline:", round(seasonal_cv, 3))

    # 5. Linear Regression
    print("\n3. LINEAR REGRESSION")
    print("-" * 45)

    linear_model = Pipeline([
        ("scaler", StandardScaler()),
        ("model", LinearRegression())
    ])

    linear_scores = cross_val_score(
        linear_model,
        X_train,
        y_train,
        cv=cv,
        scoring="neg_root_mean_squared_error",
        n_jobs=-1
    )

    linear_cv = -linear_scores.mean()

    print("Linear Regression CV RMSE:", round(linear_cv, 3))

    linear_model.fit(X_train, y_train)
    linear_predictions = linear_model.predict(X_test)

    # 6. Ridge Regression tuning
    print("\n4. RIDGE REGRESSION TUNING")
    print("-" * 45)

    ridge_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", Ridge())
    ])

    parameters = {
        "model__alpha": [0.01, 0.1, 1, 10, 100, 500]
    }

    ridge_search = GridSearchCV(
        ridge_pipeline,
        parameters,
        cv=cv,
        scoring="neg_root_mean_squared_error",
        n_jobs=-1,
        refit=True,
        verbose=1
    )

    ridge_search.fit(X_train, y_train)

    ridge_model = ridge_search.best_estimator_
    ridge_cv = -ridge_search.best_score_

    print("Best Ridge parameters:", ridge_search.best_params_)
    print("Ridge CV RMSE:", round(ridge_cv, 3))

    ridge_predictions = ridge_model.predict(X_test)

    # 7. Test-set evaluation
    print("\n5. FINAL TEST PERFORMANCE")
    print("-" * 45)

    predictions = {
        "Naive Baseline": X_test["DEMAND_LAG_1"].to_numpy(),
        "Seasonal Naive": X_test["DEMAND_LAG_7"].to_numpy(),
        "Linear Regression": linear_predictions,
        "Ridge Regression": ridge_predictions
    }

    results = []

    for name, predicted in predictions.items():
        results.append(
            calculate_metrics(y_test, predicted, name)
        )

    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values("RMSE").reset_index(drop=True)

    print(results_df.round(3).to_string(index=False))

    # 8. Save outputs
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    (OUTPUT_DIR / "reports").mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "predictions").mkdir(parents=True, exist_ok=True)

    joblib.dump(
        linear_model,
        MODEL_DIR / "linear_regression_model.joblib"
    )

    joblib.dump(
        ridge_model,
        MODEL_DIR / "ridge_regression_model.joblib"
    )

    results_df.to_csv(
        OUTPUT_DIR / "reports" / "linear_model_comparison.csv",
        index=False
    )

    cv_results = pd.DataFrame([
        {"Model": "Naive Baseline", "CV_RMSE": baseline_cv},
        {"Model": "Seasonal Naive", "CV_RMSE": seasonal_cv},
        {"Model": "Linear Regression", "CV_RMSE": linear_cv},
        {"Model": "Ridge Regression", "CV_RMSE": ridge_cv}
    ])

    cv_results.to_csv(
        OUTPUT_DIR / "reports" / "linear_cv_results.csv",
        index=False
    )

    prediction_df = pd.DataFrame({
        "DATE": test_dates.to_numpy(),
        "ACTUAL_DEMAND": y_test.to_numpy(),
        "NAIVE_PREDICTION": predictions["Naive Baseline"],
        "SEASONAL_NAIVE_PREDICTION": predictions["Seasonal Naive"],
        "LINEAR_PREDICTION": predictions["Linear Regression"],
        "RIDGE_PREDICTION": predictions["Ridge Regression"]
    })

    prediction_df.to_csv(
        OUTPUT_DIR / "predictions" / "linear_test_predictions.csv",
        index=False
    )

    print("\n6. SAVED OUTPUTS")
    print("-" * 45)
    print("Model comparison: outputs/reports/linear_model_comparison.csv")
    print("CV comparison: outputs/reports/linear_cv_results.csv")
    print("Predictions: outputs/predictions/linear_test_predictions.csv")

    print("\n" + "=" * 65)
    print("LINEAR MODEL EXPERIMENTS COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    run_linear_experiments()
