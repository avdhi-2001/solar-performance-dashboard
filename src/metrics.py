from pathlib import Path
import pandas as pd


IN_PATH = Path("data/processed/solar_reporting_daily.csv")
OUT_PATH = Path("data/processed/solar_kpis_for_powerbi.csv")


def main() -> None:
    if not IN_PATH.exists():
        raise FileNotFoundError(f"Missing file: {IN_PATH}. Run src/etl.py first.")

    df = pd.read_csv(IN_PATH)

    # Make sure date is a proper date column
    df["date"] = pd.to_datetime(df["date"])

    # Simple anomaly flag: significantly below baseline
    # (Tuneable threshold; -0.05 means 5 percentage points below baseline CF)
    df["anomaly_flag"] = (df["variance_to_baseline"] <= -0.05).fillna(False)

    # Keep only the columns we want in Power BI
    out = df[
        [
            "country",
            "date",
            "energy_mwh",
            "avg_capacity_mw",
            "capacity_factor",
            "baseline_cf_30d",
            "variance_to_baseline",
            "anomaly_flag",
            "points",
        ]
    ].copy()

    # Optional: add month for easy slicers
    out["month"] = out["date"].dt.to_period("M").astype(str)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_PATH, index=False)

    print(f"Saved: {OUT_PATH}")
    print(out.head(10).to_string(index=False))
    print("\nAnomaly days flagged:", int(out["anomaly_flag"].sum()))


if __name__ == "__main__":
    main()