# Duka Sales and Agent Cleanup

**Author:** Buhle Pearl Nkosi · **Cohort:** 1Million Devs · Week 3 Assignment (PLP Data Analytics)

## Summary of both engagements
1. **Duka Electronics sales exploration** (`duka_sales_exploration.ipynb`): first-five-minutes inspection, derived columns (revenue, month, weekday, is_weekend, price_band), manager questions, branch/channel analysis, the Premium-Online Nairobi and Mombasa export (`outputs/premium_online_coast_capital.csv`) and an Excel workbook (`excel/duka_branch_summary.xlsx`) with SUMIFS, XLOOKUP and branch-by-channel totals that match pandas.
2. **Agent network clean-up** (`cleaning_pipeline.py`, `agent_cleanup.ipynb`): a reusable `clean_agent_data(txns, agents)` function returning `(clean_df, log)`, a data-quality audit, a validated left-join merge, a county summary, a weekly pivot and a Data Quality Report organised by the six dimensions, with a privacy paragraph. Output: `outputs/agent_transactions_clean.csv`.

## Duka Executive Summary
1. Duka Electronics recorded 1,000 orders worth KES 71,792,500 between 01 Jan 2026 and 29 Jun 2026.
2. Nairobi is the top branch with KES 26,106,100, 36.4% of revenue, versus Mombasa at 19.5%.
3. Laptops generate KES 41,535,000 (57.9% of revenue), the largest of the five products.
4. Online orders number 320 (32.0% of orders) with an average of KES 71,207, against KES 70,759 in-store.
5. Premium-priced products (Laptop and Tablet) account for 84.8% of revenue from 435 orders.

## Agent data: before and after
| | Rows |
|---|---|
| Raw transactions | **2,025** |
| Clean transactions | **2,000** |
| Removed (exact duplicates) | 25 |
| Transactions with unknown agents (kept, county "Unknown") | 15 |

## How to regenerate the data and run the notebooks
1. `pip install -r requirements.txt`
2. `python generate_data.py` writes `duka_sales.csv` (seed 2026) and `agents.csv` + `agent_transactions.csv` (seed 44).
3. Run `duka_sales_exploration.ipynb` top to bottom (Kernel → Restart & Run All).
4. Run `agent_cleanup.ipynb` top to bottom. It imports `clean_agent_data` from `cleaning_pipeline.py` and writes `outputs/agent_transactions_clean.csv`.

Raw generated CSVs are not committed (see `.gitignore`); only `outputs/` and `excel/` hold data.

## Repository layout
`README.md` · `generate_data.py` · `requirements.txt` · `duka_sales_exploration.ipynb` · `agent_cleanup.ipynb` · `cleaning_pipeline.py` · `excel/duka_branch_summary.xlsx` · `outputs/premium_online_coast_capital.csv` · `outputs/agent_transactions_clean.csv`
