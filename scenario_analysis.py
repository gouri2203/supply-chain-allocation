"""Scenario and sensitivity runs."""
import numpy as np, pandas as pd
from feasibility import eligible, capacities
from optimization_model import solve

def make_elig(data, fixed_port=True):
    return {"orders": data["OrderList"].reset_index(drop=True),
            "plants": eligible(data, fixed_port).reset_index(drop=True)}

def add_orders(e, share, seed):
    """Resample whole historical orders (assumed future order mix)."""
    idx = np.random.default_rng(seed).choice(len(e["orders"]), round(share*len(e["orders"])), replace=True)
    return {k: pd.concat([v, v.iloc[idx]], ignore_index=True) for k, v in e.items()}

def summarise(name, out, caps, base):
    served = out.plant.notna()
    row = dict(scenario=name, orders=len(out), assigned=int(served.sum()),
               unassigned=int((~served).sum()), cost=out.cost.sum(),
               unserved_units=int(out.qty[~served].sum()),
               status="All served" if served.all() else "Shortfall")
    row["cost_diff"] = row["cost"] - base.cost.sum() if base is not None else 0.0
    if base is not None:   # compare only the original orders
        a = out.plant.iloc[:len(base)].fillna("NONE").values
        row["changed"] = int((a != base.plant.fillna("NONE").values).sum())
    else:
        row["changed"] = 0
    return row

def run_all(data):
    A, B = make_elig(data, True), make_elig(data, False)
    c9 = capacities(data, 9)
    spec = [("S1 Baseline", A, c9, {}, 1.0),
            ("S2 Capacity -10%", A, capacities(data, 9, .9), {}, 1.0),
            ("S3 PLANT03 cost +15%", A, c9, {"PLANT03": 1.15}, 1.0),
            ("S4 Orders +10%", add_orders(A, .10, 0), c9, {}, 1.0),
            ("S5 Alternative ports (B)", B, c9, {}, 1.0),
            ("S6 Quantities +10%", A, c9, {}, 1.1)]
    outs, rows, util, base = {}, [], {}, None
    for name, e, caps, cm, qm in spec:
        out = solve(data, e, caps, cm, qm)
        rows.append(summarise(name, out, caps, base))
        base = out if base is None else base
        outs[name] = out
        util[name] = {p: out.plant.eq(p).sum() / caps[p] * 100 for p in caps}
    sens = []
    for f in [.85, .90, .95, 1.0, 1.05, 1.10, 1.15]:
        o = solve(data, A, capacities(data, 9, f))
        sens.append(("Capacity factor", f, int(o.plant.isna().sum()), o.cost.sum()))
    for h in [7, 8, 9, 10, 11, 12]:
        o = solve(data, A, capacities(data, h))
        sens.append(("Horizon days", h, int(o.plant.isna().sum()), o.cost.sum()))
    for p in ["PLANT03", "PLANT12", "PLANT16"]:
        for m in [.8, 1.2, 1.5]:
            o = solve(data, A, c9, {p: m})
            sens.append((f"{p} cost factor", m, int(o.plant.isna().sum()), o.cost.sum()))
    seeds = [int(solve(data, add_orders(A, .10, s), c9).plant.isna().sum()) for s in range(20)]
    o = solve(data, A, capacities(data, 9, .9), protect_units=False)
    sens.append(("Naive cost-only tie-break at -10%", 0.9, int(o.plant.isna().sum()), o.cost.sum()))
    sens = pd.DataFrame(sens, columns=["test", "value", "unassigned", "cost"])
    return pd.DataFrame(rows), pd.DataFrame(util), sens, seeds, outs, A
