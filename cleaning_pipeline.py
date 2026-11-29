"""Reusable cleaning pipeline for the agent network data.

Author: Buhle Pearl Nkosi | Cohort: 1Million Devs

Every rule is applied in code (no hard-coded row numbers, no manual edits),
so next week's extract can be cleaned with one call:

    clean_df, log = clean_agent_data(txns, agents)
"""
import numpy as np
import pandas as pd

TYPE_MAP = {
    "deposit": "Deposit", "dep": "Deposit",
    "withdrawal": "Withdrawal", "withdraw": "Withdrawal", "wd": "Withdrawal",
}
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y"]


def _note(log, issue, dimension, column, rows, action):
    """Append one audit entry to the log."""
    log.append({"issue": issue, "dimension": dimension, "column": column,
                "rows_affected": int(rows), "action": action})


def _parse_dates(series):
    """Parse a text column that mixes several known date formats."""
    text = series.astype("string").str.strip()
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        parsed = parsed.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    return parsed


def clean_agent_data(txns, agents, as_of=None):
    """Clean agent transactions, merge agent counties and return (clean_df, log).

    Parameters
    ----------
    txns : DataFrame
        Raw transactions with txn_id, agent_id, txn_type, amount, txn_date
        (and optionally customer_phone).
    agents : DataFrame
        Raw agents with agent_id and county (and optionally agent_name,
        agent_phone).
    as_of : Timestamp, optional
        Latest plausible transaction date. Defaults to today.

    Returns
    -------
    clean_df : DataFrame
        One row per unique txn_id with numeric amount, ISO txn_date, the flags
        amount_imputed, is_outlier, date_invalid and agent_unknown, and the
        agent county from a LEFT merge. Personal columns (phones, names) are
        dropped for privacy.
    log : list of dict
        One entry per issue: issue, dimension, column, rows_affected, action.
    """
    log = []
    as_of = pd.Timestamp.today().normalize() if as_of is None else pd.Timestamp(as_of)
    t = txns.copy()
    a = agents.copy()
    _note(log, "Raw transaction rows loaded", "Completeness", "(all)", len(t), "Starting point")

    # ---- Consistency: text normalisation -------------------------------
    for col in ["txn_id", "agent_id"]:
        before = t[col].copy()
        t[col] = t[col].astype("string").str.strip().str.upper()
        _note(log, f"Stray spaces / lower case in {col}", "Consistency", col,
              (before.astype("string") != t[col]).sum(), "Stripped and upper-cased")

    before = t["txn_type"].copy()
    t["txn_type"] = (t["txn_type"].astype("string").str.strip().str.lower()
                     .map(TYPE_MAP))
    changed = (before.astype("string") != t["txn_type"]).sum()
    _note(log, "Inconsistent txn_type spelling/case", "Consistency", "txn_type",
          changed, "Mapped to 'Deposit' / 'Withdrawal'")
    bad_type = t["txn_type"].isna()
    _note(log, "Unrecognised txn_type", "Validity", "txn_type", bad_type.sum(),
          "Rows removed (cannot be classified)")
    t = t[~bad_type]

    # ---- Uniqueness ---------------------------------------------------
    n0 = len(t)
    t = t.drop_duplicates()
    _note(log, "Exact duplicate rows", "Uniqueness", "(all)", n0 - len(t), "Dropped, kept first")
    n0 = len(t)
    t = t.drop_duplicates(subset="txn_id", keep="first")
    _note(log, "Repeated txn_id with different values", "Uniqueness", "txn_id",
          n0 - len(t), "Dropped, kept first")

    # ---- Validity / Completeness: amount --------------------------------
    raw_amount = t["amount"].copy()
    text = (raw_amount.astype("string").str.upper()
            .str.replace("KES", "", regex=False)
            .str.replace(",", "", regex=False).str.strip())
    t["amount"] = pd.to_numeric(text, errors="coerce")
    text_amounts = (text.notna() & (text != raw_amount.astype("string").str.strip())).sum()
    _note(log, "Amount stored as text (KES / commas)", "Consistency", "amount",
          text_amounts, "Converted to numeric")
    missing = t["amount"].isna()
    _note(log, "Missing or unparseable amount", "Completeness", "amount",
          missing.sum(), "Flagged amount_imputed, filled with median of valid amounts")
    negative = t["amount"] < 0
    _note(log, "Negative amount", "Validity", "amount", negative.sum(),
          "Treated as invalid: flagged amount_imputed, filled with median")
    t.loc[negative, "amount"] = np.nan
    t["amount_imputed"] = t["amount"].isna()

    # ---- Accuracy: outliers (flag first, never delete) ----------------
    q1, q3 = t["amount"].quantile([0.25, 0.75])
    upper = q3 + 1.5 * (q3 - q1)
    median = t["amount"].median()
    t["amount"] = t["amount"].fillna(median)
    t["is_outlier"] = t["amount"] > upper
    _note(log, f"High-value outliers (> Q3 + 1.5*IQR = {upper:,.0f})", "Accuracy",
          "amount", t["is_outlier"].sum(), "Kept and flagged is_outlier for review")

    # ---- Consistency / Timeliness: dates --------------------------------
    parsed = _parse_dates(t["txn_date"])
    mixed = (t["txn_date"].astype("string").str.strip() != parsed.dt.strftime("%Y-%m-%d")) & parsed.notna()
    _note(log, "Mixed date formats", "Consistency", "txn_date", mixed.sum(),
          "Parsed to datetime, stored as ISO YYYY-MM-DD")
    unparsed = parsed.isna()
    _note(log, "Unparseable or missing date", "Validity", "txn_date", unparsed.sum(),
          "Set blank and flagged date_invalid")
    future = parsed > as_of
    _note(log, f"Future-dated transactions (after {as_of:%Y-%m-%d})", "Timeliness",
          "txn_date", future.sum(), "Date blanked and flagged date_invalid; row kept")
    t["date_invalid"] = unparsed | future
    parsed = parsed.mask(future)
    t["txn_date"] = parsed.dt.strftime("%Y-%m-%d")

    # ---- Privacy: drop personal columns ---------------------------------
    pii = [c for c in ["customer_phone"] if c in t.columns]
    _note(log, "Customer phone numbers (personal data)", "Privacy", ",".join(pii) or "customer_phone",
          t[pii[0]].notna().sum() if pii else 0, "Dropped from the clean output")
    t = t.drop(columns=pii)

    # ---- Agents table -----------------------------------------------------
    a["agent_id"] = a["agent_id"].astype("string").str.strip().str.upper()
    cty = a["county"].astype("string")
    a["county"] = cty.str.strip().str.title()
    _note(log, "Inconsistent county spelling/case in agents", "Consistency", "county",
          (cty != a["county"]).sum(), "Stripped and title-cased")
    _note(log, "Agents with missing county", "Completeness", "county",
          a["county"].isna().sum(), "Set to 'Unknown'")
    a["county"] = a["county"].fillna("Unknown")
    n0 = len(a)
    a = a[["agent_id", "county"]].drop_duplicates(subset="agent_id", keep="first")
    _note(log, "Duplicate agent rows", "Uniqueness", "agent_id", n0 - len(a), "Dropped, kept first")

    # ---- Merge: LEFT join so unknown agents are kept ---------------------
    n_before = len(t)
    merged = t.merge(a, on="agent_id", how="left", validate="many_to_one", indicator=True)
    assert len(merged) == n_before, "merge changed the number of transactions"
    merged["agent_unknown"] = merged["_merge"] == "left_only"
    merged["county"] = merged["county"].fillna("Unknown")
    merged = merged.drop(columns="_merge")
    _note(log, "Transactions whose agent_id is not in agents", "Validity", "agent_id",
          merged["agent_unknown"].sum(),
          "Kept via left join, county set to 'Unknown', flagged agent_unknown")

    cols = ["txn_id", "agent_id", "county", "txn_type", "amount", "txn_date",
            "amount_imputed", "is_outlier", "date_invalid", "agent_unknown"]
    clean_df = merged[cols].reset_index(drop=True)
    clean_df = clean_df.astype({"txn_id": object, "agent_id": object, "county": object,
                                "txn_type": object, "txn_date": object, "amount": float,
                                "is_outlier": bool})
    _note(log, "Clean transaction rows produced", "Completeness", "(all)", len(clean_df), "Final output")
    return clean_df, log
