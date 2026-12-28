"""Two-stage LP for order-to-plant allocation (transportation structure)."""
import pandas as pd
import pulp

def solve(data, elig, caps, cost_mult=None, qty_mult=1.0, protect_units=True):
    """Stage 1: minimise unassigned orders. Stage 2: minimise warehouse cost
    without letting the unassigned count rise."""
    orders = elig["orders"]; plants_of = elig["plants"]
    cost = dict(zip(data["WhCosts"].WH, data["WhCosts"]["Cost/unit"]))
    for p, m in (cost_mult or {}).items():
        cost[p] *= m
    qty = (orders["Unit quantity"] * qty_mult).tolist()
    n = len(orders)

    model = pulp.LpProblem("allocation", pulp.LpMinimize)
    # x[k,i]: share of order k given to eligible plant i. Continuous on purpose:
    # the transportation structure makes simplex solutions whole numbers.
    x = {(k, p): pulp.LpVariable(f"x_{k}_{p}", 0, 1)
         for k, ps in enumerate(plants_of) for p in ps}
    u = [pulp.LpVariable(f"u_{k}", 0, 1) for k in range(n)]   # unassigned
    by_plant = {}
    for (k, p), v in x.items():
        by_plant.setdefault(p, []).append(v)
    # C1: each order is assigned once or explicitly left unassigned.
    for k, ps in enumerate(plants_of):
        model += pulp.lpSum(x[k, p] for p in ps) + u[k] == 1
    # C2: orders handled by a plant cannot exceed horizon capacity.
    for p, vs in by_plant.items():
        model += pulp.lpSum(vs) <= caps[p]
    # Product, port and VMI rules (C3-C5): ineligible x[k,i] are never created.

    def run(stage):
        model.solve(pulp.PULP_CBC_CMD(msg=False))
        if pulp.LpStatus[model.status] != "Optimal":
            raise RuntimeError(f"{stage}: solver status {pulp.LpStatus[model.status]}")

    model.setObjective(pulp.lpSum(u)); run("stage 1")
    shortfall = round(pulp.value(model.objective))
    model += pulp.lpSum(u) <= shortfall
    # Stage 2: keep as many UNITS as possible, then minimise warehouse cost.
    # Without the penalty the solver rejects the largest orders to "save" money.
    # One weighted objective (not an extra constraint) keeps the LP integral.
    PENALTY = 1e6 if protect_units else 0.0
    model.setObjective(pulp.lpSum(qty[k] * cost[p] * v for (k, p), v in x.items())
                       + pulp.lpSum(PENALTY * qty[k] * u[k] for k in range(n)))
    run("stage 2")

    values = [v.value() for v in x.values()]
    if any(min(abs(a), abs(1 - a)) > 1e-6 for a in values):
        raise RuntimeError("Fractional solution: integrality argument violated")
    plant = [None] * n
    for (k, p), v in x.items():
        if v.value() > 0.5:
            plant[k] = p
    out = orders.assign(plant=plant, qty=qty)
    out["cost"] = out.qty * out.plant.map(cost)
    validate(out, plants_of, caps, shortfall)
    return out

def validate(out, plants_of, caps, shortfall):
    """Independent re-check that does not use the solver's model."""
    assert out.plant.isna().sum() == shortfall
    for p, ps in zip(out.plant, plants_of):
        assert p is None or pd.isna(p) or p in ps, "eligibility broken"
    for p, load in out.plant.value_counts().items():
        assert load <= caps[p], f"capacity broken at {p}"
