# Lesson 01 - Raw Data Quality Check

## What we did

Before analyzing conversion, we first checked whether the raw event log is usable.

Raw file:

```text
data/raw/UserBehavior.csv
```

The file has no header. We assign these column names:

```text
user_id,item_id,category_id,behavior_type,event_ts
```

## Why this step matters

In a real data analyst role, you should not start by drawing charts. You first need to answer:

- How many rows are there?
- What is one row supposed to represent?
- Are the behavior values valid?
- Is the date range reasonable?
- Are there obvious bad records?

Interview sentence:

> I first profiled the raw event log to confirm the grain, behavior values, row volume, entity coverage, and timestamp validity before building any business metrics.

## Tool choice

The raw CSV is about 3.42 GB and has more than 100 million rows. A normal Python row-by-row scan was too slow for this local workflow, so we switched to DuckDB.

DuckDB lets us query a large CSV directly with SQL-like syntax without loading the whole file into Excel or memory.

Interview sentence:

> Because the raw CSV was large, I used DuckDB to query it directly instead of loading the full file into Excel or pandas memory.

## Results

| Metric | Value |
|---|---:|
| Total raw rows | 100,150,807 |
| Rows with valid broad timestamp range | 100,150,489 |
| Users | 987,994 |
| Items | 4,162,022 |
| Categories | 9,439 |
| Invalid timestamp rows | 318 |
| Rows inside expected business window | 100,095,231 |
| Rows outside expected business window | 55,576 |
| Outside expected business window share | 0.055492% |

Expected business window used here:

```text
2017-11-25 to 2017-12-03
```

## Behavior distribution

Full raw behavior distribution:

| Behavior | Event count | Share |
|---|---:|---:|
| `pv` | 89,716,264 | 89.5812% |
| `cart` | 5,530,446 | 5.5221% |
| `fav` | 2,888,258 | 2.8839% |
| `buy` | 2,015,839 | 2.0128% |

Behavior distribution within the expected business window:

| Behavior | Event count | Share |
|---|---:|---:|
| `pv` | 89,660,688 | 89.5754% |
| `cart` | 5,530,446 | 5.5252% |
| `fav` | 2,888,258 | 2.8855% |
| `buy` | 2,015,839 | 2.0139% |

## How to interpret this

The dataset is usable for the project because:

- The behavior values match the expected four event types: `pv`, `fav`, `cart`, and `buy`.
- The dataset has enough volume for funnel analysis, user segmentation, category analysis, and purchase propensity modeling.
- The abnormal timestamp issue is very small by share, around 0.0555% outside the expected business window.

The dataset needs cleaning because:

- Some timestamps are outside the expected 2017-11-25 to 2017-12-03 window.
- 318 rows have timestamps outside a broad valid Unix timestamp range.
- We should filter to the expected business window before calculating final business metrics.

## Decision

For all later analysis, use only rows where:

```sql
event_ts BETWEEN 1511539200 AND 1512316799
```

This keeps the analysis aligned with the official data period and removes abnormal dates.

Interview sentence:

> I found a small number of records outside the expected data period, so I filtered the analysis to the official event window before calculating conversion and user segmentation metrics.

## Files created or used

- `scripts/profile_raw_data_duckdb.py`
- `data/processed/raw_profile_summary_duckdb.csv`
- `docs/data_dictionary.md`
- `sql/01_data_quality.sql`
