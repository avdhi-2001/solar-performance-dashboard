from pathlib import Path
import pandas as pd


IN_PATH = Path("data/processed/solar_reporting_daily.csv")
REPORT_PATH = Path("data/processed/qa_report.txt")


def main() -> None:
    if not IN_PATH.exists():
        raise FileNotFoundError(f"Missing file: {IN_PATH}. Run src/etl.py first.")

    df = pd.read_csv(IN_PATH)

    checks = []

    # Basic shape
    checks.append(f"Rows: {len(df):,}")
    checks.append(f"Columns: {len(df.columns)}")

    # Duplicates
    dup = df.duplicated(subset=["country", "date"]).sum()
    checks.append(f"Duplicate (country,date) rows: {int(dup):,}")

    # Missing values
    missing = df.isna().sum().sort_values(ascending=False)
    checks.append("\nMissing values by column:")
    checks.extend([f"  {col}: {int(cnt):,}" for col, cnt in missing.items()])

    # Range checks
    bad_cf = ((df["capacity_factor"] < 0) | (df["capacity_factor"] > 1)).sum()
    checks.append(f"\nCapacity factor outside [0,1]: {int(bad_cf):,}")

    # Outlier check (simple): variance_to_baseline very large magnitude
    # (This is heuristic; later we can refine to z-score / IQR.)
    if "variance_to_baseline" in df.columns:
        outliers = (df["variance_to_baseline"].abs() > 0.15).sum()
        checks.append(f"Variance-to-baseline abs > 0.15 (flagged): {int(outliers):,}")

    # Data continuity
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    span = (df["date"].max() - df["date"].min()).days
    checks.append(f"\nDate span (days): {span:,}")
    checks.append(f"Start date: {df['date'].min().date()}")
    checks.append(f"End date: {df['date'].max().date()}")

    report = "\n".join(checks)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report)

    print(report)
    print(f"\nSaved QA report: {REPORT_PATH}")


if __name__ == "__main__":
    main()