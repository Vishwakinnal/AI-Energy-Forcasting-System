
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from src.utils.config import PROCESSED_DATA_DIR, OUTPUT_DIR


DATA_PATH = PROCESSED_DATA_DIR / "cleaned_daily_data.csv"
FIGURE_DIR = OUTPUT_DIR / "figures"
REPORT_DIR = OUTPUT_DIR / "reports"

FIGURE_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")


def run_eda():
    print("\n" + "=" * 65)
    print("EXPLORATORY DATA ANALYSIS")
    print("=" * 65)

    # 1. Load processed data
    df = pd.read_csv(DATA_PATH)
    df["DATE"] = pd.to_datetime(df["DATE"])

    df = df.sort_values("DATE").reset_index(drop=True)

    # 2. Create calendar features for analysis
    df["YEAR"] = df["DATE"].dt.year
    df["MONTH"] = df["DATE"].dt.month
    df["MONTH_NAME"] = df["DATE"].dt.month_name()
    df["DAY_OF_WEEK"] = df["DATE"].dt.day_name()
    df["SEASON"] = df["MONTH"].map({
        12: "Winter", 1: "Winter", 2: "Winter",
        3: "Summer", 4: "Summer", 5: "Summer",
        6: "Monsoon", 7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
        10: "Post-Monsoon", 11: "Post-Monsoon"
    })

    target = "POWER_DEMAND"

    print("\n1. DATASET SUMMARY")
    print("-" * 45)
    print("Records:", len(df))
    print("Date range:", df["DATE"].min(), "to", df["DATE"].max())
    print("\nDemand statistics:")
    print(df[target].describe().round(2).to_string())

    # 3. Daily demand trend
    plt.figure(figsize=(14, 5))
    plt.plot(df["DATE"], df[target], linewidth=1)
    plt.title("Daily Electricity Peak Demand Over Time")
    plt.xlabel("Date")
    plt.ylabel("Peak Demand (MW)")
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "01_daily_demand_trend.png", dpi=300)
    plt.close()

    # 4. Monthly demand analysis
    monthly = (
        df.groupby("MONTH_NAME", observed=False)[target]
        .agg(["mean", "max", "min"])
        .reset_index()
    )

    month_order = [
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ]

    monthly["MONTH_NAME"] = pd.Categorical(
        monthly["MONTH_NAME"],
        categories=month_order,
        ordered=True
    )

    monthly = monthly.sort_values("MONTH_NAME")

    plt.figure(figsize=(12, 5))
    sns.barplot(data=monthly, x="MONTH_NAME", y="mean")
    plt.title("Average Electricity Demand by Month")
    plt.xlabel("Month")
    plt.ylabel("Average Peak Demand (MW)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "02_monthly_demand.png", dpi=300)
    plt.close()

    # 5. Weekly demand analysis
    weekday_order = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    weekly = (
        df.groupby("DAY_OF_WEEK")[target]
        .mean()
        .reindex(weekday_order)
        .reset_index()
    )

    plt.figure(figsize=(10, 5))
    sns.barplot(data=weekly, x="DAY_OF_WEEK", y=target)
    plt.title("Average Electricity Demand by Day of Week")
    plt.xlabel("Day of Week")
    plt.ylabel("Average Peak Demand (MW)")
    plt.xticks(rotation=30)
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "03_weekly_demand.png", dpi=300)
    plt.close()

    # 6. Seasonal demand analysis
    season_order = [
        "Winter", "Summer", "Monsoon", "Post-Monsoon"
    ]

    seasonal = (
        df.groupby("SEASON")[target]
        .agg(["mean", "max", "min", "count"])
        .reindex(season_order)
        .reset_index()
    )

    plt.figure(figsize=(9, 5))
    sns.barplot(data=seasonal, x="SEASON", y="mean")
    plt.title("Average Electricity Demand by Season")
    plt.xlabel("Season")
    plt.ylabel("Average Peak Demand (MW)")
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "04_seasonal_demand.png", dpi=300)
    plt.close()

    # 7. Weather-demand relationships
    weather_columns = [
        "temp", "tempmax", "tempmin", "feelslike",
        "humidity", "precip", "windspeed",
        "cloudcover", "solarradiation", "uvindex"
    ]

    available_weather = [
        col for col in weather_columns if col in df.columns
    ]

    weather_correlation = (
        df[available_weather + [target]]
        .corr(numeric_only=True)[target]
        .drop(target)
        .sort_values(ascending=False)
    )

    plt.figure(figsize=(10, 6))
    sns.barplot(
        x=weather_correlation.values,
        y=weather_correlation.index
    )
    plt.title("Correlation Between Weather Variables and Demand")
    plt.xlabel("Pearson Correlation")
    plt.ylabel("Weather Variable")
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "05_weather_correlation.png", dpi=300)
    plt.close()

    # 8. Temperature versus demand
    plt.figure(figsize=(8, 5))
    sns.regplot(
        data=df,
        x="temp",
        y=target,
        scatter_kws={"alpha": 0.5},
        line_kws={"color": "red"}
    )
    plt.title("Temperature versus Electricity Demand")
    plt.xlabel("Temperature")
    plt.ylabel("Peak Demand (MW)")
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "06_temperature_demand.png", dpi=300)
    plt.close()

    # 9. High-demand days
    threshold = df[target].quantile(0.90)
    high_demand = df[df[target] >= threshold].copy()

    high_demand = high_demand[
        ["DATE", target, "temp", "humidity", "conditions"]
    ].sort_values(target, ascending=False)

    # 10. Save analytical tables
    monthly.to_csv(REPORT_DIR / "monthly_demand_analysis.csv", index=False)
    weekly.to_csv(REPORT_DIR / "weekly_demand_analysis.csv", index=False)
    seasonal.to_csv(REPORT_DIR / "seasonal_demand_analysis.csv", index=False)
    weather_correlation.to_csv(
        REPORT_DIR / "weather_demand_correlation.csv",
        header=["correlation"]
    )
    high_demand.to_csv(
        REPORT_DIR / "high_demand_days.csv",
        index=False
    )

    # 11. Print findings
    print("\n2. MONTHLY DEMAND")
    print("-" * 45)
    print(monthly.round(2).to_string(index=False))

    print("\n3. WEEKLY DEMAND")
    print("-" * 45)
    print(weekly.round(2).to_string(index=False))

    print("\n4. SEASONAL DEMAND")
    print("-" * 45)
    print(seasonal.round(2).to_string(index=False))

    print("\n5. WEATHER CORRELATION")
    print("-" * 45)
    print(weather_correlation.round(3).to_string())

    print("\n6. HIGH-DEMAND ANALYSIS")
    print("-" * 45)
    print("90th percentile threshold:", round(threshold, 2), "MW")
    print("Number of high-demand days:", len(high_demand))
    print("\nTop 10 high-demand days:")
    print(high_demand.head(10).to_string(index=False))

    print("\n7. GENERATED FIGURES")
    print("-" * 45)
    for file in sorted(FIGURE_DIR.glob("*.png")):
        print(file.name)

    print("\n" + "=" * 65)
    print("EXPLORATORY DATA ANALYSIS COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    run_eda()
