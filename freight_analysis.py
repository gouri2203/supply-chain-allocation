"""Price historical lanes. Charge formula is an ASSUMPTION: max(minimum cost, rate*weight)."""
import numpy as np
import pandas as pd

KEYS_L = ["Carrier", "Origin Port", "Destination Port", "Service Level", "TPT"]
KEYS_R = ["Carrier", "orig_port_cd", "dest_port_cd", "svc_cd", "tpt_day_cnt"]

def price(orders, rates):
    rates = rates[~rates.is_duplicate].drop(columns="excel_row")
    paid = orders[orders["Service Level"] != "CRF"]
    m = paid.merge(rates, left_on=KEYS_L, right_on=KEYS_R, suffixes=("", "_rate"))
    m = m[m.Weight.between(m.minm_wgh_qty, m.max_wgh_qty)].copy()
    m["charge"] = np.maximum(m["minimum cost"], m["rate"] * m["Weight"])
    s = m.groupby("order_key").charge.agg(n="size", low="min", high="max")

    out = orders[["order_key", "excel_row", "Carrier", "Origin Port",
                  "Service Level", "TPT", "Weight"]].join(s, on="order_key")
    out["status"] = np.select(
        [out["Service Level"] == "CRF", out.n == 1, out.n > 1],
        ["CRF", "UNIQUE", "AMBIGUOUS"], default="NO_WEIGHT_BAND")
    # Ambiguous rows keep BOTH bounds; "primary" is the lower one by assumption.
    out["primary"] = out.low
    return out
