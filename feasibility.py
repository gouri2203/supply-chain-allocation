"""Max-flow test: the fewest orders that must stay unassigned."""
import networkx as nx
import numpy as np
import pandas as pd

def eligible(data, fixed_port=True):
    o = data["OrderList"]
    by_prod = data["ProductsPerPlant"].groupby("Product ID")["Plant Code"].apply(set).to_dict()
    vmi = data["VmiCustomers"].groupby("Plant Code").Customers.apply(set).to_dict()
    ports = data["PlantPorts"].groupby("Plant Code").Port.apply(set).to_dict()
    return pd.Series([
        tuple(sorted(p for p in by_prod.get(i, ())
              if (p not in vmi or c in vmi[p])
              and (not fixed_port or q in ports.get(p, ()))))
        for i, c, q in zip(o["Product ID"], o.Customer, o["Origin Port"])], index=o.index)

def capacities(data, days, factor=1.0):
    d = data["WhCapacities"]
    # Round DOWN; the tiny constant guards against floating-point error.
    return {p: int(np.floor(c * days * factor + 1e-9))
            for p, c in zip(d["Plant ID"], d["Daily Capacity"])}

def unassigned(elig, caps):
    g = nx.DiGraph()
    for j, (plants, count) in enumerate(elig.value_counts().items()):
        g.add_edge("source", j, capacity=int(count))
        for p in plants:
            g.add_edge(j, p, capacity=int(count))
    for p, c in caps.items():
        g.add_edge(p, "sink", capacity=c)
    return len(elig) - nx.maximum_flow_value(g, "source", "sink")

def min_days(data, elig, factor=1.0):
    return next((h for h in range(1, 61)
                 if unassigned(elig, capacities(data, h, factor)) == 0), None)
