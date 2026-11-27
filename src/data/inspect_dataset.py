
import pandas as pd

from src.utils.config import (
    DATASET_PATH,
    OUTPUT_DIR,
    TARGET_COLUMN,
    DATE_COLUMN
)


def inspect_dataset():

    print("\n" + "=" * 60)
    print("AI SMART ENERGY FORECASTING")
    print("DATASET INSPECTION")
    print("=" * 60)

    # 1. Check whether the dataset exists
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    # 2. Load the original dataset
    df = pd.read_csv(DATASET_PATH)

    # Remove accidental spaces from column names
    df.columns = df.columns.str.strip()

    print("\n1. DATASET OVERVIEW")
    print("-" * 40)

    print("Dataset shape:", df.shape)
    print("Total records:", len(df))
    print("Total columns:", len(df.columns))

    # 3. Identify date column
    date_candidates = [
        DATE_COLUMN,
        "datetime",
        "date",
        "Date",
        "timestamp",
        "Timestamp"
    ]

    date_col = next(
        (col for col in date_candidates if col in df.columns),
        None
    )

    if date_col is None:
        raise ValueError(
            "No recognized date column found. "
            f"Available columns: {list(df.columns)}"
        )

    df[date_col] = pd.to_datetime(
        df[date_col],
        errors="coerce"
    )

    # 4. Validate target column
    if TARGET_COLUMN not in df.columns:
        raise ValueError(
            f"Target column '{TARGET_COLUMN}' not found. "
            f"Available columns: {list(df.columns)}"
        )

    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce"
    )

    print("\n2. DATE INFORMATION")
    print("-" * 40)

    print("Date column:", date_col)
    print("Invalid dates:", df[date_col].isna().sum())
    print("First date:", df[date_col].min())
    print("Last date:", df[date_col].max())

    # 5. Missing values
    print("\n3. MISSING VALUES")
    print("-" * 40)

    missing = df.isnull().sum()
    missing = missing[missing > 0]

    if missing.empty:
        print("No missing values found.")
    else:
        print(missing.to_string())

    # 6. Duplicate records
    print("\n4. DUPLICATE CHECK")
    print("-" * 40)

    print("Duplicate rows:", df.duplicated().sum())

    valid_dates = df[date_col].dropna()

    print(
        "Duplicate dates:",
        valid_dates.duplicated().sum()
    )

    # 7. Electricity demand analysis
    print("\n5. ELECTRICITY DEMAND")
    print("-" * 40)

    target = df[TARGET_COLUMN]

    print("Target column:", TARGET_COLUMN)
    print("Missing demand values:", target.isna().sum())
    print("Zero-demand records:", (target == 0).sum())
    print("Negative-demand records:", (target < 0).sum())

    print("\nDemand statistics:")
    print(target.describe().to_string())

    # 8. Missing calendar dates
    print("\n6. DATE GAP ANALYSIS")
    print("-" * 40)

    valid_unique_dates = (
        df[date_col]
        .dropna()
        .drop_duplicates()
        .sort_values()
    )

    if not valid_unique_dates.empty:
        expected_dates = pd.date_range(
            start=valid_unique_dates.min(),
            end=valid_unique_dates.max(),
            freq="D"
        )

        missing_dates = expected_dates.difference(
            valid_unique_dates
        )

        print("Expected daily dates:", len(expected_dates))
        print("Available unique dates:", len(valid_unique_dates))
        print("Missing calendar dates:", len(missing_dates))

        if len(missing_dates) > 0:
            print("\nMissing dates:")
            for date in missing_dates:
                print(date.date())
    else:
        missing_dates = []

    # 9. Data types
    print("\n7. COLUMN DATA TYPES")
    print("-" * 40)

    print(df.dtypes.to_string())

    # 10. Generate quality report
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report_path = OUTPUT_DIR / "dataset_audit.txt"

    with open(report_path, "w", encoding="utf-8") as file:
        file.write("DELHI ELECTRICITY DATASET AUDIT\n")
        file.write("=" * 50 + "\n\n")

        file.write(f"Dataset shape: {df.shape}\n")
        file.write(f"Date column: {date_col}\n")
        file.write(f"Target column: {TARGET_COLUMN}\n")
        file.write(f"First date: {df[date_col].min()}\n")
        file.write(f"Last date: {df[date_col].max()}\n")
        file.write(
            f"Duplicate rows: {df.duplicated().sum()}\n"
        )
        file.write(
            f"Missing demand values: {target.isna().sum()}\n"
        )
        file.write(
            f"Zero-demand records: {(target == 0).sum()}\n"
        )
        file.write(
            f"Negative-demand records: {(target < 0).sum()}\n"
        )
        file.write(
            f"Missing calendar dates: {len(missing_dates)}\n"
        )

        file.write("\nMISSING VALUES BY COLUMN:\n")
        file.write(missing.to_string() if not missing.empty
                   else "None")

        file.write("\n\nCOLUMN DATA TYPES:\n")
        file.write(df.dtypes.to_string())

    # 11. Save column summary
    column_summary = pd.DataFrame({
        "Column": df.columns,
        "Data_Type": df.dtypes.astype(str).values,
        "Missing_Values": df.isnull().sum().values,
        "Missing_Percentage": (
            df.isnull().mean().values * 100
        ).round(2)
    })

    column_summary.to_csv(
        OUTPUT_DIR / "column_summary.csv",
        index=False
    )

    print("\n" + "=" * 60)
    print("DATASET INSPECTION COMPLETED")
    print("=" * 60)

    print("Audit report:", report_path)
    print("Column summary:", OUTPUT_DIR / "column_summary.csv")


if __name__ == "__main__":
    inspect_dataset()
