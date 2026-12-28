"""Clean copies of the raw sheets and log every issue found."""
import pandas as pd

def clean(raw):
    data, log = {}, []

    def note(sheet, row, key, issue, action, status="Open"):
        log.append(dict(sheet=sheet, excel_row=row, key=key, issue=issue,
                        action=action, status=status))

    # Trim headers and text cells on a copy only.
    for name, frame in raw.items():
        d = frame.copy()
        d.columns = d.columns.str.strip()
        for col in d.select_dtypes(include=["object", "string"]):
            d[col] = d[col].str.strip()
        d["excel_row"] = d.index + 2          # header is row 1
        data[name] = d
        for col in d.columns[d.isna().any()]:
            note(name, "", col, "Missing values", "Flagged")

    o, f = data["OrderList"], data["FreightRates"]

    # Keep the ID exactly; add a text key. The suffix is NOT stripped.
    o["order_key"] = o["Order ID"].map(lambda v: f"{v:.1f}")
    if o["order_key"].duplicated().any():
        raise ValueError("Order IDs are not unique")
    if o["order_key"].str.endswith(".7").all():
        note("OrderList", "all", "Order ID",
             "Every ID ends in .7; meaning is undocumented",
             "Preserved and used as an opaque identifier")

    # Weights below 0.01 kg are suspicious but not provably wrong.
    for _, r in o[o["Weight"] < 0.01].iterrows():
        kind = "Zero weight" if r["Weight"] == 0 else "Weight below 0.01"
        note("OrderList", r.excel_row, r.order_key, kind,
             "Kept in allocation (weight is not in the objective); flagged")

    # Exact duplicate tariffs: flag the repeat, keep the first.
    cols = [c for c in f.columns if c != "excel_row"]
    f["is_duplicate"] = f.duplicated(subset=cols)
    for _, r in f[f.is_duplicate].iterrows():
        note("FreightRates", r.excel_row, r.Carrier, "Exact duplicate rate row",
             "Excluded from matching; retained in cleaned file", "Resolved")

    # Plant-code consistency across the four plant tables.
    master = set(data["WhCapacities"]["Plant ID"])
    for sheet in ["ProductsPerPlant", "PlantPorts"]:
        d = data[sheet]
        for _, r in d[~d["Plant Code"].isin(master)].iterrows():
            note(sheet, r.excel_row, r["Plant Code"],
                 f"Unknown plant code (product {r.get('Product ID','')})",
                 "Not mapped to PLANT19; no order uses this product")
    return data, pd.DataFrame(log)
