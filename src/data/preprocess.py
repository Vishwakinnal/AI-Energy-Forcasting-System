
import pandas as pd

from src.utils.config import DATASET_PATH, PROCESSED_DATA_DIR, OUTPUT_DIR


def clean_dataset():
    print("\n" + "=" * 60)
    print("DATA CLEANING PIPELINE")
    print("=" * 60)

    # 1. Load original dataset
    df = pd.read_csv(DATASET_PATH)
    df.columns = df.columns.str.strip()

    original_rows = len(df)

    # 2. Validate required columns
    required_columns = ["DATE", "POWER_DEMAND"]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(f"Required column missing: {column}")

    # 3. Convert date and target columns
    df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
    df["POWER_DEMAND"] = pd.to_numeric(
        df["POWER_DEMAND"], errors="coerce"
    )

    # 4. Remove records with invalid dates or missing demand
    invalid_mask = (
        df["DATE"].isna()
        | df["POWER_DEMAND"].isna()
    )

    invalid_rows = df.loc[invalid_mask].copy()
    df = df.loc[~invalid_mask].copy()

    # 5. Identify zero and negative demand records
    zero_rows = df[df["POWER_DEMAND"] == 0].copy()
    negative_rows = df[df["POWER_DEMAND"] < 0].copy()

    # 6. Exclude zero and negative demand from modelling data
    df = df[df["POWER_DEMAND"] > 0].copy()

    # 7. Remove columns not suitable for the first model
    columns_to_drop = [
        "preciptype",
        "name",
        "datetime",
        "sunrise",
        "sunset",
        "description",
        "stations"
    ]

    existing_drop_columns = [
        col for col in columns_to_drop if col in df.columns
    ]

    df = df.drop(columns=existing_drop_columns)

    # 8. Sort chronologically
    df = df.sort_values("DATE").reset_index(drop=True)

    # 9. Save processed dataset
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    cleaned_path = PROCESSED_DATA_DIR / "cleaned_daily_data.csv"
    zero_path = OUTPUT_DIR / "excluded_zero_demand_records.csv"
    invalid_path = OUTPUT_DIR / "excluded_invalid_records.csv"
    report_path = OUTPUT_DIR / "cleaning_report.txt"

    df.to_csv(cleaned_path, index=False)
    zero_rows.to_csv(zero_path, index=False)
    invalid_rows.to_csv(invalid_path, index=False)

    # 10. Create cleaning report
    report = f"""
AI-POWERED SMART ENERGY FORECASTING
DATA CLEANING REPORT
========================================

Original records: {original_rows}
Records after invalid date/demand removal: {original_rows - len(invalid_rows)}
Invalid records excluded: {len(invalid_rows)}
Zero-demand records excluded: {len(zero_rows)}
Negative-demand records identified: {len(negative_rows)}
Final modelling records: {len(df)}

Columns removed:
{existing_drop_columns}

Final columns:
{df.columns.tolist()}

Date range:
{df['DATE'].min()} to {df['DATE'].max()}

Target column: POWER_DEMAND

Target statistics:
{df['POWER_DEMAND'].describe().to_string()}

Missing values in final dataset:
{df.isna().sum().to_string()}

Important:
- Original raw dataset was not modified.
- Missing calendar dates were not artificially filled.
- Zero-demand records were preserved in a separate audit file.
- Missing weather values, if any, were not automatically imputed.
"""

    report_path.write_text(report, encoding="utf-8")

    # 11. Display results
    print("\nCLEANING SUMMARY")
    print("-" * 40)
    print("Original records:", original_rows)
    print("Invalid records excluded:", len(invalid_rows))
    print("Zero-demand records excluded:", len(zero_rows))
    print("Negative-demand records identified:", len(negative_rows))
    print("Final modelling records:", len(df))

    print("\nFinal dataset shape:", df.shape)
    print("Final columns:", df.columns.tolist())

    print("\nRemaining missing values:")
    print(df.isna().sum().to_string())

    print("\nSaved files:")
    print("Cleaned dataset:", cleaned_path)
    print("Zero-demand audit:", zero_path)
    print("Invalid-record audit:", invalid_path)
    print("Cleaning report:", report_path)

    print("\n" + "=" * 60)
    print("DATA CLEANING COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    clean_dataset()
