"""Reusable cleaning pipeline for the agent network data.
Author: Buhle Pearl Nkosi | Cohort: 1Million Devs

Usage: clean_df, log = clean_agent_data(txns, agents)
"""
import numpy as np
import pandas as pd

TYPES = {"deposit": "Deposit", "withdrawal": "Withdrawal", "withdraw": "Withdrawal"}
DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%b-%Y"]


def clean_agent_data(txns, agents, as_of=None):
    """Clean agent transactions, merge the agent county, return (clean_df, log).

    Rules (all applied in code, no manual edits): standardise text and txn_type;
    drop duplicate txn_id (keeping the copy with a known agent); convert amount to
    numeric; flag then median-impute missing/invalid amounts (amount_imputed);
    flag IQR outliers (is_outlier) without deleting them; parse mixed date formats
    to ISO and blank future dates (date_invalid); LEFT-merge the agent county and
    flag unknown agents (agent_unknown); drop personal columns if present.

    Returns
    -------
    clean_df : DataFrame, one row per txn_id, with the county from the merge.
    log : list of dicts with keys issue, dimension, column, rows_affected, action.
    """
    log = []

    def note(issue, dim, col, rows, action):
        log.append({"issue": issue, "dimension": dim, "column": col,
                    "rows_affected": int(rows), "action": action})

    as_of = pd.Timestamp.today().normalize() if as_of is None else pd.Timestamp(as_of)
    t, a = txns.copy(), agents.copy()
    note("Raw transaction rows received", "Completeness", "(all)", len(t), "Starting point")

    # Consistency: text columns and txn_type
    for c in ["txn_id", "agent_id"]:
        old = t[c].astype("string")
        t[c] = old.str.strip().str.upper()
        note(f"Stray spaces/case in {c}", "Consistency", c, (old != t[c]).sum(), "Stripped, upper-cased")
    old = t["txn_type"].astype("string")
    t["txn_type"] = old.str.strip().str.lower().map(TYPES)
    note("Inconsistent txn_type spelling", "Consistency", "txn_type", (old != t["txn_type"]).sum(),
         "Standardised to Deposit / Withdrawal")
    bad = t["txn_type"].isna()
    note("Unclassifiable txn_type", "Validity", "txn_type", bad.sum(), "Rows removed")
    t = t[~bad]

    # Agent register
    a["agent_id"] = a["agent_id"].astype("string").str.strip().str.upper()
    a["county"] = a["county"].astype("string").str.strip().str.title().fillna("Unknown")
    a = a.drop_duplicates("agent_id")

    # Uniqueness: duplicate txn_id, keep the copy whose agent is in the register
    n0 = len(t)
    t["_known"] = t["agent_id"].isin(a["agent_id"])
    t = (t.reset_index().sort_values(["_known", "index"], ascending=[False, True])
          .drop_duplicates("txn_id").sort_values("index").drop(columns=["index", "_known"])
          .reset_index(drop=True))
    note("Duplicate transactions (same txn_id)", "Uniqueness", "txn_id", n0 - len(t),
         "Removed; kept the copy with a known agent")

    # Completeness / Validity: amount (flag first, then fill)
    raw = t["amount"].astype("string")
    txt = raw.str.upper().str.replace("KES", "", regex=False).str.replace(",", "", regex=False).str.strip()
    t["amount"] = pd.to_numeric(txt, errors="coerce")
    t.loc[t["amount"] < 0, "amount"] = np.nan
    t["amount_imputed"] = t["amount"].isna()
    note("Missing, 'N/A' or invalid amount", "Completeness", "amount", t["amount_imputed"].sum(),
         "Flagged amount_imputed; filled with median of valid amounts")

    # Accuracy: IQR outliers (flagged, never deleted)
    q1, q3 = t["amount"].quantile([0.25, 0.75])
    fence = q3 + 1.5 * (q3 - q1)
    t["amount"] = t["amount"].fillna(t["amount"].median())
    t["is_outlier"] = t["amount"] > fence
    note(f"Amounts above IQR fence (KES {fence:,.0f})", "Accuracy", "amount", t["is_outlier"].sum(),
         "Kept; flagged is_outlier")

    # Consistency / Validity / Timeliness: dates
    d = pd.Series(pd.NaT, index=t.index, dtype="datetime64[ns]")
    s = t["txn_date"].astype("string").str.strip()
    for f in DATE_FORMATS:
        d = d.fillna(pd.to_datetime(s, format=f, errors="coerce"))
    note("Non-ISO date format", "Consistency", "txn_date",
         ((s != d.dt.strftime("%Y-%m-%d")) & d.notna()).sum(), "Parsed; stored as YYYY-MM-DD")
    future = d > as_of
    note("Future-dated transactions", "Timeliness", "txn_date", future.sum(), "Date blanked, flagged")
    t["date_invalid"] = d.isna() | future
    t["txn_date"] = d.mask(future).dt.strftime("%Y-%m-%d")

    # Privacy: drop personal columns if the extract has any
    pii = [c for c in ["customer_phone", "phone", "customer_name"] if c in t.columns]
    t = t.drop(columns=pii)

    # Merge: LEFT join keeps unknown agents; validate prevents row multiplication
    n0 = len(t)
    m = t.merge(a[["agent_id", "county"]], on="agent_id", how="left",
                validate="many_to_one", indicator=True)
    assert len(m) == n0, "merge changed the row count"
    m["agent_unknown"] = m["_merge"] == "left_only"
    m["county"] = m["county"].fillna("Unknown")
    note("agent_id not in agent register", "Validity", "agent_id", m["agent_unknown"].sum(),
         "Kept (left join); county 'Unknown'; flagged agent_unknown")

    cols = ["txn_id", "agent_id", "county", "txn_type", "amount", "txn_date",
            "amount_imputed", "is_outlier", "date_invalid", "agent_unknown"]
    clean_df = m[cols].astype({c: object for c in ["txn_id", "agent_id", "county", "txn_type", "txn_date"]}
                              | {"amount": float, "is_outlier": bool}).reset_index(drop=True)
    note("Clean rows produced", "Completeness", "(all)", len(clean_df), "Final output")
    return clean_df, log
