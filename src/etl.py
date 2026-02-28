import argparse
from pathlib import Path
import pandas as pd


RAW_PATH = Path("data/raw/time_series_15min_singleindex.csv")
OUT_PATH = Path("data/processed/solar_reporting_daily.csv")


def pick_column(df: pd.DataFrame, suffix: str, country: str) -> str:
    """
    Find a column like 'DE_solar_generation_actual' given suffix and country.
    """
    exact = f"{country}{suffix}"
    if exact in df.columns:
        return exact

    # Fallback: try to find any column that ends with the suffix and starts with the country code
    candidates = [c for c in df.columns if c.startswith(country) and c.endswith(suffix)]
    if candidates:
        return candidates[0]

    raise ValueError(
        f"Could not find a column for country='{country}' and suffix='{suffix}'. "
        f"Example expected: '{country}{suffix}'."
    )


def main(country: str) -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"Raw file not found: {RAW_PATH}")

    # OPSD file typically has a datetime column like 'utc_timestamp'
    df = pd.read_csv(RAW_PATH)

    # Detect timestamp column
    ts_col = None
    for c in ["utc_timestamp", "timestamp", "date_time", "datetime"]:
        if c in df.columns:
            ts_col = c
            break
    if ts_col is None:
        # sometimes the first column is the timestamp
        ts_col = df.columns[0]

    df[ts_col] = pd.to_datetime(df[ts_col], errors="coerce")
    df = df.dropna(subset=[ts_col]).sort_values(ts_col)

    # Select solar generation + solar capacity columns for a chosen country
    gen_col = pick_column(df, "_solar_generation_actual", country)
    cap_col = pick_column(df, "_solar_capacity", country)

    out = df[[ts_col, gen_col, cap_col]].rename(
        columns={ts_col: "timestamp", gen_col: "solar_mw", cap_col: "capacity_mw"}
    )

    # Basic cleaning / QA-friendly steps
    out["solar_mw"] = pd.to_numeric(out["solar_mw"], errors="coerce")
    out["capacity_mw"] = pd.to_numeric(out["capacity_mw"], errors="coerce")

    # Remove duplicates on timestamp (keep last)
    out = out.drop_duplicates(subset=["timestamp"], keep="last")

    # Keep non-negative generation
    out.loc[out["solar_mw"] < 0, "solar_mw"] = 0

    # Drop rows where capacity is missing or non-positive (can't compute capacity factor)
    out = out.dropna(subset=["solar_mw", "capacity_mw"])
    out = out[out["capacity_mw"] > 0]

    # Aggregate to daily KPIs
    out["date"] = out["timestamp"].dt.date

    # 15-min resolution → energy (MWh) ≈ sum(MW) * 0.25 hours
    daily = (
        out.groupby("date", as_index=False)
        .agg(
            avg_capacity_mw=("capacity_mw", "mean"),
            energy_mwh=("solar_mw", lambda s: s.sum() * 0.25),
            points=("solar_mw", "size"),
            missing_generation=("solar_mw", lambda s: s.isna().sum()),
        )
    )

    # Capacity factor = energy / (capacity * 24h)
    daily["capacity_factor"] = daily["energy_mwh"] / (daily["avg_capacity_mw"] * 24.0)

    # Baseline = 30-day rolling median capacity factor (simple “expected” line)
    daily = daily.sort_values("date")
    daily["baseline_cf_30d"] = daily["capacity_factor"].rolling(30, min_periods=7).median()
    daily["variance_to_baseline"] = daily["capacity_factor"] - daily["baseline_cf_30d"]

    daily.insert(0, "country", country)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(OUT_PATH, index=False)

    print(f"Saved: {OUT_PATH}")
    print(daily.head(10).to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ETL for OPSD solar performance daily KPIs.")
    parser.add_argument("--country", default="DE", help="Country code, e.g., DE, FR, GB, IT, ES, etc.")
    args = parser.parse_args()
    main(args.country)