
import warnings
import joblib
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV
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


def tune_models():

    print("\n" + "=" * 65)
    print("TIME-SERIES HYPERPARAMETER TUNING")
    print("=" * 65)

    # 1. Load dataset
    df = pd.read_csv(DATA_PATH)
    df["DATE"] = pd.to_datetime(df["DATE"])
    df = df.sort_values("DATE").reset_index(drop=True)

    target = "POWER_DEMAND"

    feature_columns = [
        col for col in df.columns
        if col not in ["DATE", target]
    ]

    X = df[feature_columns]
    y = df[target]

    # 2. Preserve the final 20% as untouched test data
    split_index = int(len(df) * 0.80)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    test_dates = df["DATE"].iloc[split_index:]

    print("\n1. DATA PARTITION")
    print("-" * 45)
    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))
    print("Training ends:", df["DATE"].iloc[split_index - 1])
    print("Testing starts:", test_dates.iloc[0])

    # 3. Time-series cross-validation
    time_cv = TimeSeriesSplit(n_splits=5)

    # 4. Tune Random Forest
    print("\n2. RANDOM FOREST HYPERPARAMETER TUNING")
    print("-" * 45)

    rf = RandomForestRegressor(
        random_state=42,
        n_jobs=-1
    )

    rf_parameters = {
        "n_estimators": [200, 400],
        "max_depth": [8, 12, None],
        "min_samples_leaf": [2, 4]
    }

    rf_search = GridSearchCV(
        estimator=rf,
        param_grid=rf_parameters,
        cv=time_cv,
        scoring="neg_root_mean_squared_error",
        n_jobs=-1,
        refit=True,
        verbose=1
    )

    rf_search.fit(X_train, y_train)

    tuned_rf = rf_search.best_estimator_

    print("\nBest Random Forest parameters:")
    print(rf_search.best_params_)
    print("Best cross-validation RMSE:",
          round(-rf_search.best_score_, 3))

    # 5. Tune MLP Neural Network
    print("\n3. MLP NEURAL NETWORK TUNING")
    print("-" * 45)

    mlp_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("model", MLPRegressor(
            activation="relu",
            solver="adam",
            max_iter=1500,
            early_stopping=False,
            random_state=42
        ))
    ])

    mlp_parameters = {
        "model__hidden_layer_sizes": [
            (32,),
            (64, 32)
        ],
        "model__alpha": [
            0.0001,
            0.01
        ],
        "model__learning_rate_init": [
            0.001
        ]
    }

    mlp_search = GridSearchCV(
        estimator=mlp_pipeline,
        param_grid=mlp_parameters,
        cv=time_cv,
        scoring="neg_root_mean_squared_error",
        n_jobs=1,
        refit=True,
        verbose=1
    )

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        mlp_search.fit(X_train, y_train)

    tuned_mlp = mlp_search.best_estimator_

    print("\nBest MLP parameters:")
    print(mlp_search.best_params_)
    print("Best cross-validation RMSE:",
          round(-mlp_search.best_score_, 3))

    for warning in caught:
        print("\nMLP warning:", warning.message)

    # 6. Evaluate on the untouched test set
    print("\n4. FINAL TEST-SET EVALUATION")
    print("-" * 45)

    baseline_predictions = X_test["DEMAND_LAG_1"]
    rf_predictions = tuned_rf.predict(X_test)
    mlp_predictions = tuned_mlp.predict(X_test)

    results = [
        calculate_metrics(
            y_test, baseline_predictions, "Naive Baseline"
        ),
        calculate_metrics(
            y_test, rf_predictions, "Tuned Random Forest"
        ),
        calculate_metrics(
            y_test, mlp_predictions, "Tuned MLP"
        )
    ]

    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values("RMSE").reset_index(drop=True)

    print(results_df.round(3).to_string(index=False))

    # 7. Save tuned models
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    PREDICTION_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        tuned_rf,
        MODEL_DIR / "tuned_random_forest.joblib"
    )

    joblib.dump(
        tuned_mlp,
        MODEL_DIR / "tuned_mlp.joblib"
    )

    # 8. Save results
    results_df.to_csv(
        REPORT_DIR / "tuned_model_comparison.csv",
        index=False
    )

    cv_results = pd.DataFrame([
        {
            "Model": "Random Forest",
            "Best CV RMSE": -rf_search.best_score_,
            "Best Parameters": str(rf_search.best_params_)
        },
        {
            "Model": "MLP",
            "Best CV RMSE": -mlp_search.best_score_,
            "Best Parameters": str(mlp_search.best_params_)
        }
    ])

    cv_results.to_csv(
        REPORT_DIR / "hyperparameter_search_results.csv",
        index=False
    )

    predictions = pd.DataFrame({
        "DATE": test_dates.to_numpy(),
        "ACTUAL_DEMAND": y_test.to_numpy(),
        "NAIVE_PREDICTION": baseline_predictions.to_numpy(),
        "TUNED_RF_PREDICTION": rf_predictions,
        "TUNED_MLP_PREDICTION": mlp_predictions
    })

    predictions.to_csv(
        PREDICTION_DIR / "tuned_test_predictions.csv",
        index=False
    )

    print("\n5. SAVED FILES")
    print("-" * 45)
    print("Tuned RF:", MODEL_DIR / "tuned_random_forest.joblib")
    print("Tuned MLP:", MODEL_DIR / "tuned_mlp.joblib")
    print("Model comparison:", REPORT_DIR / "tuned_model_comparison.csv")
    print("CV results:", REPORT_DIR / "hyperparameter_search_results.csv")
    print("Test predictions:", PREDICTION_DIR / "tuned_test_predictions.csv")

    print("\n" + "=" * 65)
    print("HYPERPARAMETER TUNING COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    tune_models()
