"""Reusable cleaning pipeline for the mobile-money agent network data.

Author: Buhle Pearl Nkosi | Cohort: 1Million Devs

Every cleaning rule is applied in code (no hard-coded row numbers, no manual
edits), so next week's extract is cleaned with one call:

    clean_df, log = clean_agent_data(txns, agents)
"""
import numpy as np
import pandas as pd

TYPE_MAP = {
    "deposit": "Deposit",
    "withdrawal": "Withdrawal", "withdraw": "Withdrawal",
}
DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%b-%Y"]
PERSONAL_COLUMNS = ["customer_phone", "phone", "customer_name", "customer_id_number"]


def _note(log, issue, dimension, column, rows, action):
    """Append one audit entry (a dict) to the log."""
    log.append({"issue": issue, "dimension": dimension, "column": column,
                "rows_affected": int(rows), "action": action})


def _parse_dates(series):
    """Parse a text column that mixes several known date formats into datetime."""
    text = series.astype("string").str.strip()
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        parsed = parsed.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    return parsed


def clean_agent_data(txns, agents, as_of=None):
    """Clean agent transactions, merge the agent county, and return (clean_df, log).

    Parameters
    ----------
    txns : DataFrame
        Raw transactions: txn_id, agent_id, txn_type, amount, txn_date.
    agents : DataFrame
        Agent register: agent_id, county (and optionally onboarded).
    as_of : Timestamp, optional
        Latest plausible transaction date. Defaults to today.

    Returns
    -------
    clean_df : DataFrame
        One row per unique txn_id with txn_type in {Deposit, Withdrawal}, numeric
        amount, ISO (YYYY-MM-DD) txn_date, the agent county from a LEFT merge, and
        the flag columns amount_imputed, is_outlier, date_invalid and
        agent_unknown. Personal columns, if present, are dropped.
    log : list of dict
        One entry per issue with keys issue, dimension, column, rows_affected and
        action. Build the audit table with pd.DataFrame(log).
    """
    log = []
    as_of = pd.Timestamp.today().normalize() if as_of is None else pd.Timestamp(as_of)
    t = txns.copy()
    a = agents.copy()
    _note(log, "Raw transaction rows received", "Completeness", "(all)", len(t), "Starting point")

    # ---- Consistency: text columns -------------------------------------------
    for col in ["txn_id", "agent_id"]:
        before = t[col].astype("string")
        t[col] = before.str.strip().str.upper()
        _note(log, f"Stray spaces or lower case in {col}", "Consistency", col,
              (before != t[col]).sum(), "Stripped and upper-cased")

    before = t["txn_type"].astype("string")
    t["txn_type"] = before.str.strip().str.lower().map(TYPE_MAP)
    _note(log, "Inconsistent txn_type (case, trailing spaces)", "Consistency", "txn_type",
          (before != t["txn_type"]).sum(), "Standardised to 'Deposit' / 'Withdrawal'")
    bad_type = t["txn_type"].isna()
    _note(log, "txn_type that cannot be classified", "Validity", "txn_type", bad_type.sum(),
          "Rows removed (not Deposit or Withdrawal)")
    t = t[~bad_type]

    # ---- Agent register (cleaned first so duplicates can prefer known agents) --
    a["agent_id"] = a["agent_id"].astype("string").str.strip().str.upper()
    county_raw = a["county"].astype("string")
    a["county"] = county_raw.str.strip().str.title()
    _note(log, "Inconsistent county spelling in agent register", "Consistency", "county",
          (county_raw != a["county"]).sum(), "Stripped and title-cased")
    _note(log, "Agents with missing county", "Completeness", "county",
          a["county"].isna().sum(), "Set to 'Unknown'")
    a["county"] = a["county"].fillna("Unknown")
    n_agents = len(a)
    a = a.drop_duplicates(subset="agent_id", keep="first")
    _note(log, "Duplicate agents in register", "Uniqueness", "agent_id",
          n_agents - len(a), "Dropped, kept first")

    # ---- Uniqueness: duplicate transactions ------------------------------------
    n0 = len(t)
    exact = t.duplicated().sum()
    # If a repeated txn_id has conflicting agent_ids, keep the copy whose agent exists.
    t["_known"] = t["agent_id"].isin(a["agent_id"])
    t = (t.reset_index().sort_values(["_known", "index"], ascending=[False, True])
          .drop_duplicates(subset="txn_id", keep="first")
          .sort_values("index").drop(columns=["index", "_known"]).reset_index(drop=True))
    _note(log, "Duplicate transactions (same txn_id)", "Uniqueness", "txn_id", n0 - len(t),
          f"Removed ({exact} exact copies; the rest differed only in agent_id); kept the copy with a known agent")

    # ---- Completeness / Validity: amount ---------------------------------------
    raw_amount = t["amount"].astype("string")
    text = (raw_amount.str.upper().str.replace("KES", "", regex=False)
            .str.replace(",", "", regex=False).str.strip())
    t["amount"] = pd.to_numeric(text, errors="coerce")
    n_text = (text.notna() & (text != raw_amount.str.strip())).sum()
    _note(log, "Amount stored with text (KES, commas)", "Consistency", "amount", n_text,
          "Converted to numeric")
    n_na_string = (raw_amount.str.strip().str.upper().isin(["N/A", "NA", "NULL", "NONE", ""])).sum()
    _note(log, "Amount recorded as the text 'N/A' (or similar)", "Validity", "amount",
          n_na_string, "Converted to missing, then imputed")
    n_blank = t["amount"].isna().sum()
    _note(log, "Missing or non-numeric amount (blank + 'N/A')", "Completeness", "amount",
          n_blank, "Flagged amount_imputed, then filled with the median")
    negative = t["amount"] < 0
    _note(log, "Negative amount", "Validity", "amount", negative.sum(),
          "Treated as invalid: flagged amount_imputed, filled with the median")
    t.loc[negative, "amount"] = np.nan
    t["amount_imputed"] = t["amount"].isna()          # flag FIRST ...

    # ---- Accuracy: IQR outliers (flagged, never deleted) ----------------------
    q1, q3 = t["amount"].quantile([0.25, 0.75])
    upper = q3 + 1.5 * (q3 - q1)
    median = t["amount"].median()
    t["amount"] = t["amount"].fillna(median)          # ... then fill
    t["is_outlier"] = t["amount"] > upper
    _note(log, f"Suspicious high amounts (> Q3 + 1.5*IQR = KES {upper:,.0f})", "Accuracy",
          "amount", t["is_outlier"].sum(), "Kept; flagged is_outlier for investigation")

    # ---- Consistency / Validity / Timeliness: dates --------------------------
    parsed = _parse_dates(t["txn_date"])
    iso_text = parsed.dt.strftime("%Y-%m-%d")
    _note(log, "Non-ISO date format (e.g. 2026/03/15)", "Consistency", "txn_date",
          ((t["txn_date"].astype("string").str.strip() != iso_text) & parsed.notna()).sum(),
          "Parsed to datetime and stored as YYYY-MM-DD")
    unparsed = parsed.isna()
    _note(log, "Missing or unparseable date", "Validity", "txn_date", unparsed.sum(),
          "Left blank and flagged date_invalid")
    future = parsed > as_of
    _note(log, f"Future-dated transactions (after {as_of:%Y-%m-%d})", "Timeliness", "txn_date",
          future.sum(), "Date blanked and flagged date_invalid; row kept")
    if "onboarded" in a.columns:
        onboard = t["agent_id"].map(a.set_index("agent_id")["onboarded"])
        early = parsed < pd.to_datetime(onboard, errors="coerce")
        _note(log, "Transaction dated before the agent was onboarded", "Timeliness",
              "txn_date", early.sum(), "Checked only; none need correcting" if early.sum() == 0
              else "Flagged date_invalid")
        unparsed = unparsed | early
    t["date_invalid"] = unparsed | future
    t["txn_date"] = parsed.mask(future).dt.strftime("%Y-%m-%d")

    # ---- Privacy: drop personal columns if the extract has any -----------------
    pii = [c for c in PERSONAL_COLUMNS if c in t.columns]
    if pii:
        _note(log, "Personal data columns present", "Privacy", ", ".join(pii), len(t),
              "Dropped from the clean output (data minimisation)")
        t = t.drop(columns=pii)

    # ---- Merge: LEFT join keeps transactions from unknown agents ---------------
    n_before = len(t)
    merged = t.merge(a[["agent_id", "county"]], on="agent_id", how="left",
                     validate="many_to_one", indicator=True)
    assert len(merged) == n_before, "merge changed the number of transactions"
    merged["agent_unknown"] = merged["_merge"] == "left_only"
    merged["county"] = merged["county"].fillna("Unknown")
    _note(log, "Transactions whose agent_id is not in the agent register", "Validity",
          "agent_id", merged["agent_unknown"].sum(),
          "Kept via left join; county set to 'Unknown'; flagged agent_unknown")

    cols = ["txn_id", "agent_id", "county", "txn_type", "amount", "txn_date",
            "amount_imputed", "is_outlier", "date_invalid", "agent_unknown"]
    clean_df = merged[cols].astype({"txn_id": object, "agent_id": object, "county": object,
                                    "txn_type": object, "txn_date": object, "amount": float,
                                    "is_outlier": bool}).reset_index(drop=True)
    _note(log, "Clean transaction rows produced", "Completeness", "(all)", len(clean_df),
          "Final output")
    return clean_df, log
