# Solar Performance Dashboard

Takes raw 15-minute solar generation data and turns it into daily KPIs you can actually read in a dashboard. Built this as a portfolio project — Germany's OPSD dataset, Looker Studio for the visuals.

The pipeline goes: raw time-series → daily aggregation → QA → anomaly flags → dashboard CSV. Nothing fancy, but it works end to end.

---

## What's in here
- Daily solar generation trends + overall totals
- Capacity factor tracked against a rolling 30-day baseline
- Anomaly flagging for days that look suspiciously low
- Top months by energy output

---

## Data source
Open Power System Data (OPSD), 15-minute resolution.

Raw file:
- `data/raw/time_series_15min_singleindex.csv`

Country used: **DE (Germany)**

---

## Repo structure
```
solar-performance-dashboard/
  README.md
  requirements.txt
  data/
    raw/
    processed/
  notebooks/
  src/
    etl.py
    validate.py
    metrics.py
  docs/
    screenshots/
      dashboard_overview.png
      dashboard_anomalies.png
```

---

## Scripts

### src/etl.py — daily rollup
Reads 15-min generation data for a given country and aggregates to daily. Computes:
- `energy_mwh` — daily total
- `avg_capacity_mw`
- `capacity_factor`
- `baseline_cf_30d` — rolling 30-day baseline
- `variance_to_baseline` — capacity_factor minus baseline

### src/validate.py — QA checks
Runs basic sanity checks and writes a report to `data/processed/qa_report.txt`. Checks for:
- row/column counts
- duplicate (country, date) pairs
- missing values per column
- capacity factor out of expected bounds
- obvious variance outliers

### src/metrics.py — dashboard dataset
Adds `month` and `anomaly_flag` columns, then writes the final CSV for Looker Studio.

---

## Output files
After running the full pipeline:

| File | What it is |
|------|-----------|
| `data/processed/solar_reporting_daily.csv` | Daily KPIs + baseline fields |
| `data/processed/qa_report.txt` | QA summary |
| `data/processed/solar_kpis_for_powerbi.csv` | Final dashboard dataset (with anomaly_flag) |

---

## Numbers from our DE run
- Daily rows: **1,824**
- Date range: 2015-01-01 to 2019-12-30
- Duplicate rows: **0**
- Anomaly days flagged: **138**
- Note: `baseline_cf_30d` is blank for the first few days — expected because the rolling baseline needs enough history.

---

## Setup

```bash
# 1. Virtual environment
cd ~/solar-performance-dashboard
python3 -m venv .venv
source .venv/bin/activate

# 2. Dependencies
pip install -r requirements.txt

# 3. Download raw data
curl -L "https://data.open-power-system-data.org/time_series/2020-10-06/time_series_15min_singleindex.csv" \
  -o data/raw/time_series_15min_singleindex.csv
```

---

## Running it

```bash
python src/etl.py --country DE
python src/validate.py
python src/metrics.py
```

---

## Looker Studio setup

Point it at `data/processed/solar_kpis_for_powerbi.csv`.

**Heads up on dates:** Looker Studio often doesn't recognise the `date` column automatically. Create a calculated field:
```
date_parsed = PARSE_DATE("%Y-%m-%d", date)
```
Use `date_parsed` as your Date dimension everywhere.

Visuals that worked well:
- Scorecards: Total Energy (SUM energy_mwh), Avg Daily Energy (AVG energy_mwh), Anomaly Days (Record Count where anomaly_flag = True)
- Line chart: `date_parsed` vs `capacity_factor` and `baseline_cf_30d`
- Bar chart: `month` vs SUM(`energy_mwh`) — top months
- Table: `date_parsed`, `baseline_cf_30d`, `capacity_factor`, `variance_to_baseline` — filtered to anomaly_flag = True

---

## Screenshots
![Dashboard Overview](docs/screenshots/dashboard_overview.png)
![Dashboard Anomalies](docs/screenshots/dashboard_anomalies.png)

---

## A few things worth knowing
- The anomaly threshold is defined in `src/metrics.py` — adjust it if the flagging feels too aggressive or too loose for your data.
- If you swap countries, double-check the column names in the OPSD file. They vary slightly.
- `baseline_cf_30d` blanks in the first few rows are not a bug — it just needs a few days of history before it kicks in.

---

**Author:** Avdhi Pagariya
