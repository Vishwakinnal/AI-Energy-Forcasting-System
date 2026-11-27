
import joblib
import pandas as pd

from sklearn.ensemble import (
    RandomForestRegressor,
    ExtraTreesRegressor,
    HistGradientBoostingRegressor
)

from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.utils.config import (
    PROCESSED_DATA_DIR,
    MODEL_DIR,
    OUTPUT_DIR
)


DATA_PATH = PROCESSED_DATA_DIR / "feature_dataset.csv"
REPORT_DIR = OUTPUT_DIR / "reports"
PREDICTION_DIR = OUTPUT_DIR / "predictions"


def calculate_metrics(actual, predicted, name):

    return {
        "Model": name,
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": mean_squared_error(actual, predicted) ** 0.5,
        "R2": r2_score(actual, predicted)
    }


def train_models():

    print("\n" + "=" * 70)
    print("ADVANCED TIME-SERIES MACHINE LEARNING")
    print("=" * 70)

    # 1. Load and sort data
    df = pd.read_csv(DATA_PATH)

    df["DATE"] = pd.to_datetime(df["DATE"])
    df = df.sort_values("DATE").reset_index(drop=True)

    target = "POWER_DEMAND"

    feature_columns = [
        col for col in df.columns
        if col not in ["DATE", target]
    ]

    X = df[feature_columns].copy()
    y = df[target].copy()

    # Ensure numeric features
    X = X.apply(pd.to_numeric, errors="coerce")

    if X.isna().any().any() or y.isna().any():
        raise ValueError(
            "Missing or non-numeric values found in model data."
        )

    # 2. Chronological holdout
    split_index = int(len(df) * 0.80)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    test_dates = df["DATE"].iloc[split_index:]

    print("\n1. DATA PARTITION")
    print("-" * 50)
    print("Total records:", len(df))
    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))
    print("Training ends:", df["DATE"].iloc[split_index - 1])
    print("Testing starts:", test_dates.iloc[0])

    # 3. Time-series cross-validation
    cv = TimeSeriesSplit(n_splits=5)

    # 4. Evaluate baseline across the same validation folds
    baseline_fold_rmse = []

    for train_index, val_index in cv.split(X_train):

        actual = y_train.iloc[val_index]
        predicted = X_train.iloc[val_index]["DEMAND_LAG_1"]

        fold_rmse = mean_squared_error(
            actual, predicted
        ) ** 0.5

        baseline_fold_rmse.append(fold_rmse)

    baseline_cv_rmse = sum(baseline_fold_rmse) / len(
        baseline_fold_rmse
    )

    print("\n2. BASELINE CROSS-VALIDATION")
    print("-" * 50)
    print("Naive Baseline CV RMSE:", round(baseline_cv_rmse, 3))

    # 5. Define candidate algorithms and search spaces
    candidates = {
        "Random Forest": {
            "estimator": RandomForestRegressor(
                random_state=42,
                n_jobs=-1
            ),
            "parameters": {
                "n_estimators": [200, 400],
                "max_depth": [8, None],
                "min_samples_leaf": [2, 4]
            }
        },

        "Extra Trees": {
            "estimator": ExtraTreesRegressor(
                random_state=42,
                n_jobs=-1
            ),
            "parameters": {
                "n_estimators": [200, 400],
                "max_depth": [8, None],
                "min_samples_leaf": [2, 4]
            }
        },

        "HistGradientBoosting": {
            "estimator": HistGradientBoostingRegressor(
                random_state=42
            ),
            "parameters": {
                "max_iter": [100, 200],
                "learning_rate": [0.03, 0.07],
                "max_leaf_nodes": [7, 15],
                "l2_regularization": [1.0]
            }
        }
    }

    fitted_models = {}
    search_results = []

    # 6. Tune each model using training data only
    for name, config in candidates.items():

        print("\n3. TUNING:", name.upper())
        print("-" * 50)

        search = GridSearchCV(
            estimator=config["estimator"],
            param_grid=config["parameters"],
            scoring="neg_root_mean_squared_error",
            cv=cv,
            n_jobs=-1,
            refit=True,
            verbose=1
        )

        search.fit(X_train, y_train)

        fitted_models[name] = search.best_estimator_

        cv_rmse = -search.best_score_

        search_results.append({
            "Model": name,
            "CV_RMSE": cv_rmse,
            "Best_Parameters": str(search.best_params_)
        })

        print("Best parameters:", search.best_params_)
        print("Best CV RMSE:", round(cv_rmse, 3))

    # 7. Select ML model using validation CV RMSE
    search_df = pd.DataFrame(search_results)

    best_name = search_df.loc[
        search_df["CV_RMSE"].idxmin(),
        "Model"
    ]

    best_ml_model = fitted_models[best_name]

    print("\n4. SELECTED ML MODEL")
    print("-" * 50)
    print("Selected:", best_name)
    print("Selection criterion: Lowest training CV RMSE")

    # 8. Evaluate all models on untouched test set
    test_predictions = {
        "Naive Baseline": X_test["DEMAND_LAG_1"].to_numpy()
    }

    for name, model in fitted_models.items():
        test_predictions[name] = model.predict(X_test)

    results = []

    for name, predictions in test_predictions.items():
        results.append(
            calculate_metrics(
                y_test,
                predictions,
                name
            )
        )

    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values("RMSE").reset_index(drop=True)

    print("\n5. FINAL TEST PERFORMANCE")
    print("-" * 65)
    print(results_df.round(3).to_string(index=False))

    # 9. Save models and reports
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    PREDICTION_DIR.mkdir(parents=True, exist_ok=True)

    for name, model in fitted_models.items():

        filename = (
            name.lower()
            .replace(" ", "_")
            + "_model.joblib"
        )

        joblib.dump(model, MODEL_DIR / filename)

    joblib.dump(
        best_ml_model,
        MODEL_DIR / "best_ml_model.joblib"
    )

    joblib.dump(
        feature_columns,
        MODEL_DIR / "feature_columns.joblib"
    )

    results_df.to_csv(
        REPORT_DIR / "advanced_model_comparison.csv",
        index=False
    )

    search_df.to_csv(
        REPORT_DIR / "advanced_cv_results.csv",
        index=False
    )

    predictions_df = pd.DataFrame({
        "DATE": test_dates.to_numpy(),
        "ACTUAL_DEMAND": y_test.to_numpy(),
        "NAIVE_PREDICTION": test_predictions["Naive Baseline"],
        "RANDOM_FOREST_PREDICTION": test_predictions["Random Forest"],
        "EXTRA_TREES_PREDICTION": test_predictions["Extra Trees"],
        "HIST_GRADIENT_BOOSTING_PREDICTION":
            test_predictions["HistGradientBoosting"]
    })

    predictions_df.to_csv(
        PREDICTION_DIR / "advanced_test_predictions.csv",
        index=False
    )

    print("\n6. SAVED OUTPUTS")
    print("-" * 50)
    print("Best ML model:", MODEL_DIR / "best_ml_model.joblib")
    print("Feature list:", MODEL_DIR / "feature_columns.joblib")
    print("CV results:", REPORT_DIR / "advanced_cv_results.csv")
    print("Test comparison:", REPORT_DIR / "advanced_model_comparison.csv")
    print("Predictions:", PREDICTION_DIR / "advanced_test_predictions.csv")

    baseline_test_rmse = results_df.loc[
        results_df["Model"] == "Naive Baseline",
        "RMSE"
    ].iloc[0]

    best_ml_test_rmse = results_df.loc[
        results_df["Model"] == best_name,
        "RMSE"
    ].iloc[0]

    print("\n7. BASELINE COMPARISON")
    print("-" * 50)
    print("Baseline test RMSE:", round(baseline_test_rmse, 3))
    print("Best ML test RMSE:", round(best_ml_test_rmse, 3))

    if best_ml_test_rmse < baseline_test_rmse:
        print("Result: Selected ML model outperformed baseline.")
    else:
        print("Result: Baseline remains the stronger test model.")

    print("\n" + "=" * 70)
    print("ADVANCED MODEL TRAINING COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    train_models()
