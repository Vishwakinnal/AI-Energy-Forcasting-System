
import pandas as pd

from src.utils.config import DATASET_PATH, OUTPUT_DIR

def investigate_data():

    print("\n" + "=" * 60)
    print("DATA QUALITY INVESTIGATION")
    print("=" * 60)

    # Load original dataset
    df = pd.read_csv(DATASET_PATH)

    df.columns = df.columns.str.strip()

    # Convert date and demand columns
    df["DATE"] = pd.to_datetime(df["DATE"], errors="coerce")
    df["POWER_DEMAND"] = pd.to_numeric(
        df["POWER_DEMAND"], errors="coerce"
    )

    # 1. Investigate zero-demand records
    print("\n1. ZERO-DEMAND RECORDS")
    print("-" * 40)

    zero_rows = df[df["POWER_DEMAND"] == 0].copy()

    columns_to_show = [
        "DATE",
        "datetime",
        "POWER_DEMAND",
        "temp",
        "humidity",
        "precip",
        "windspeed",
        "conditions"
    ]

    columns_to_show = [
        col for col in columns_to_show if col in df.columns
    ]

    print(zero_rows[columns_to_show].to_string(index=False))

    # 2. Compare DATE and datetime
    print("\n2. DATE COLUMN CONSISTENCY")
    print("-" * 40)

    df["datetime_parsed"] = pd.to_datetime(
        df["datetime"], errors="coerce"
    )

    df["date_mismatch"] = (
        df["DATE"].dt.date != df["datetime_parsed"].dt.date
    )

    print(
        "Unparseable datetime values:",
        df["datetime_parsed"].isna().sum()
    )

    print(
        "DATE and datetime mismatches:",
        df["date_mismatch"].sum()
    )

    if df["date_mismatch"].any():
        print(
            df.loc[
                df["date_mismatch"],
                ["DATE", "datetime"]
            ].to_string(index=False)
        )

    # 3. Investigate preciptype
    print("\n3. PRECIPTYPE ANALYSIS")
    print("-" * 40)

    print("Missing values:", df["preciptype"].isna().sum())
    print("\nExisting values:")
    print(df["preciptype"].value_counts(dropna=False).to_string())

    # 4. Demand distribution
    print("\n4. DEMAND DISTRIBUTION")
    print("-" * 40)

    print(df["POWER_DEMAND"].describe().to_string())

    print("\nLowest 10 non-zero demand values:")
    print(
        df.loc[df["POWER_DEMAND"] > 0, "POWER_DEMAND"]
        .nsmallest(10).to_string(index=False)
    )

    print("\nHighest 10 demand values:")
    print(
        df["POWER_DEMAND"]
        .nlargest(10).to_string(index=False)
    )

    # 5. Save investigation outputs
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    zero_path = OUTPUT_DIR / "zero_demand_investigation.csv"
    zero_rows[columns_to_show].to_csv(
        zero_path, index=False
    )

    mismatch_path = OUTPUT_DIR / "date_consistency_check.csv"
    df[
        ["DATE", "datetime", "datetime_parsed", "date_mismatch"]
    ].to_csv(mismatch_path, index=False)

    print("\n" + "=" * 60)
    print("INVESTIGATION COMPLETED")
    print("=" * 60)

    print("Zero-demand report:", zero_path)
    print("Date consistency report:", mismatch_path)


if __name__ == "__main__":
    investigate_data()
