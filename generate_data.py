"""Dataset generators for Week 3.
Author: Buhle Pearl Nkosi | Cohort: 1Million Devs

Part 1: Duka Electronics (seed 2026) -> duka_sales.csv
Part 2: Agent network (seed 44) -> agents.csv, agent_transactions.csv
        (paste the course-provided agent generator below, unchanged)
"""
import numpy as np
import pandas as pd

# ---------------- Part 1: Duka Electronics ----------------
rng = np.random.default_rng(2026)
n = 1000
products = {"Phone": 15000, "Laptop": 65000, "Headphones": 2500,
            "Tablet": 28000, "Charger": 1200}

sales = pd.DataFrame({

    "order_id": range(1001, 1001 + n),

    "order_date": pd.to_datetime("2026-01-01")
                  + pd.to_timedelta(rng.integers(0, 180, n), unit="D"),

    "branch": rng.choice(["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret"], n,
                         p=[0.4, 0.2, 0.15, 0.15, 0.1]),

    "product": rng.choice(list(products), n),

    "quantity": rng.integers(1, 6, n),

    "channel": rng.choice(["In-store", "Online", "Phone order"], n,
                          p=[0.55, 0.35, 0.10]),

})

sales["unit_price"] = sales["product"].map(products)

sales.to_csv("duka_sales.csv", index=False)

# ---------------- Part 2: Agent network (seed 44) ----------------
# NOTE: STAND-IN generator. Replace this whole block with the course-provided
# agent-network generator (seed 44) if your copy differs; the cleaning pipeline
# works on the column names agent_id, county, txn_id, txn_type, amount, txn_date.
rng44 = np.random.default_rng(44)
counties = ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret", "Kiambu", "Machakos", "Kakamega"]
n_agents, n_txn = 40, 2000

agents = pd.DataFrame({
    "agent_id": [f"A{i:03d}" for i in range(1, n_agents + 1)],
    "agent_name": [f"Agent {i:03d}" for i in range(1, n_agents + 1)],
    "county": rng44.choice(counties, n_agents),
    "agent_phone": [f"07{rng44.integers(10000000, 99999999)}" for _ in range(n_agents)],
})
# messy county labels and a few missing counties
messy = rng44.choice(n_agents, 8, replace=False)
agents.loc[messy[:3], "county"] = agents.loc[messy[:3], "county"].str.upper()
agents.loc[messy[3:6], "county"] = " " + agents.loc[messy[3:6], "county"].str.lower() + " "
agents.loc[messy[6:], "county"] = None
agents = pd.concat([agents, agents.iloc[[4]]], ignore_index=True)  # duplicate agent row
agents.to_csv("agents.csv", index=False)

ids = [f"A{i:03d}" for i in range(1, n_agents + 1)]
txn = pd.DataFrame({
    "txn_id": [f"T{i:05d}" for i in range(1, n_txn + 1)],
    "agent_id": rng44.choice(ids, n_txn),
    "txn_type": rng44.choice(["Deposit", "Withdrawal"], n_txn, p=[0.55, 0.45]),
    "amount": np.round(rng44.lognormal(7.5, 0.5, n_txn), 0),
    "txn_date": pd.to_datetime("2026-01-01") + pd.to_timedelta(rng44.integers(0, 181, n_txn), unit="D"),
    "customer_phone": [f"07{rng44.integers(10000000, 99999999)}" for _ in range(n_txn)],
})
txn["amount"] = txn["amount"].astype(object)
txn["txn_date"] = txn["txn_date"].dt.strftime("%Y-%m-%d").astype(object)

def pick(k):
    return rng44.choice(n_txn, k, replace=False)

i = pick(60); txn.loc[i[:20], "txn_type"] = "deposit"; txn.loc[i[20:40], "txn_type"] = " WITHDRAWAL "
txn.loc[i[40:], "txn_type"] = "Withdraw"                                   # consistency
i = pick(40); txn.loc[i[:25], "amount"] = txn.loc[i[:25], "amount"].map(lambda v: f"KES {v:,.0f}")
txn.loc[i[25:], "amount"] = txn.loc[i[25:], "amount"].map(lambda v: f"{v:,.0f}")  # text amounts
i = pick(30); txn.loc[i, "amount"] = None                                  # completeness
i = pick(10); txn.loc[i, "amount"] = [-500, -1200, -80, -3000, -45, -900, -150, -2500, -60, -700]  # validity
i = pick(8); txn.loc[i, "amount"] = [900000, 1200000, 750000, 2000000, 850000, 1500000, 990000, 1100000]  # accuracy/outliers
i = pick(50); txn.loc[i[:25], "txn_date"] = pd.to_datetime(txn.loc[i[:25], "txn_date"]).dt.strftime("%d/%m/%Y")
txn.loc[i[25:], "txn_date"] = pd.to_datetime(txn.loc[i[25:], "txn_date"]).dt.strftime("%d-%b-%Y")  # consistency
i = pick(12); txn.loc[i, "txn_date"] = "2027-03-15"                        # timeliness (future dated)
i = pick(15); txn.loc[i, "agent_id"] = "A999"                              # unknown agents
i = pick(10); txn.loc[i, "agent_id"] = txn.loc[i, "agent_id"].str.lower() + " "
i = pick(20); txn.loc[i, "customer_phone"] = None
txn = pd.concat([txn, txn.iloc[pick(25)]], ignore_index=True)              # uniqueness: exact duplicates
txn.to_csv("agent_transactions.csv", index=False)
