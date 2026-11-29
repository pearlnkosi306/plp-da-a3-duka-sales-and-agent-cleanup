# Duka Sales and Agent Cleanup

**Author:** Buhle Pearl Nkosi · **Cohort:** 1Million Devs · Week 3 Assignment (PLP Data Analytics)

## Summary of both engagements

**Engagement 1: Duka Electronics sales exploration** (`duka_sales_exploration.ipynb`). Explores 1,000 orders (1 Jan–29 Jun 2026, seed 2026) for the Head of Sales: first-five-minutes inspection, derived columns (`revenue`, `month`, `weekday`, `is_weekend`, `price_band`), branch and product rankings, weekend vs weekday, best and worst month, and the Premium online export for Nairobi and Mombasa (`outputs/premium_online_coast_capital.csv`, 83 orders worth KES 10,218,000). `excel/duka_branch_summary.xlsx` rebuilds the branch ranking with SUMIFS, an XLOOKUP region column and a PivotTable of revenue by branch and channel; the notebook checks every total against pandas.

**Engagement 2: Mobile-money agent network clean-up** (`cleaning_pipeline.py`, `agent_cleanup.ipynb`). Audits the unreliable transaction extract (seed 44), cleans it with the reusable `clean_agent_data(txns, agents)` function (returns `(clean_df, log)`), left-joins the agent register, validates row counts, builds the county summary by transaction type and the weekly pivot by county, and ends with a Data Quality Report organised by the six dimensions plus a privacy paragraph (Kenya Data Protection Act 2019). Output: `outputs/agent_transactions_clean.csv`.

## Duka Executive Summary

- Duka Electronics booked 1,000 orders worth KES 71,792,500 between 01 Jan and 29 Jun 2026.
- Nairobi is the top branch with KES 26,106,100, or 36.4% of revenue, almost double second-placed Mombasa at 19.5%.
- Laptops generate 57.9% of revenue (KES 41,535,000) even though Tablets sell more units (691 versus 639), because a laptop costs KES 65,000.
- April was the best month at KES 13,518,300 and June the weakest at KES 10,903,400, so the best month beat the worst by 24.0%.
- Online orders are 32.0% of all orders (320) with an average of KES 71,207 versus KES 70,759 in-store, and the 83 Premium online orders from Nairobi and Mombasa are worth KES 10,218,000.

## Agent data: before and after

| | Rows |
|---|---|
| Raw transactions (`agent_transactions.csv`) | **612** |
| Clean transactions (`outputs/agent_transactions_clean.csv`) | **600** |
| Duplicates removed | 12 |
| Transactions with unknown agents (AG099, kept with county "Unknown") | 7 |
| Amounts imputed with the median (flagged `amount_imputed`) | 20 |
| KES 250,000 spikes (flagged `is_outlier`, not deleted) | 5 |

## How to regenerate the data and run each notebook

1. Install the libraries: `pip install -r requirements.txt`
2. Regenerate the raw data: `python generate_data.py`. This writes `duka_sales.csv` (seed 2026) and `agents.csv` + `agent_transactions.csv` (seed 44).
3. Run `duka_sales_exploration.ipynb` top to bottom (Kernel → Restart & Run All). It reads `duka_sales.csv` and `excel/duka_branch_summary.xlsx`, and writes `outputs/premium_online_coast_capital.csv`.
4. Run `agent_cleanup.ipynb` top to bottom. It imports `clean_agent_data` from `cleaning_pipeline.py`, reads `agents.csv` and `agent_transactions.csv`, and writes `outputs/agent_transactions_clean.csv`.

Raw generated CSVs are not committed (see `.gitignore`); only `excel/` and `outputs/` hold data.

## Repository contents

| Path | Purpose |
|---|---|
| `README.md` | This file |
| `generate_data.py` | Both dataset generators, unchanged (Duka seed 2026; agent network seed 44) |
| `requirements.txt` | Libraries used |
| `duka_sales_exploration.ipynb` | Engagement 1 notebook (Tasks 1–9) |
| `excel/duka_branch_summary.xlsx` | SUMIFS, XLOOKUP and PivotTable workbook |
| `outputs/premium_online_coast_capital.csv` | Premium, Online orders from Nairobi and Mombasa |
| `cleaning_pipeline.py` | `clean_agent_data(txns, agents)` returning `(clean_df, log)` |
| `agent_cleanup.ipynb` | Engagement 2 notebook with audit, merge, summaries and Data Quality Report |
| `outputs/agent_transactions_clean.csv` | Clean, merged transactions |
