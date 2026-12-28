import sys
from pathlib import Path
import pandas as pd
from data_loading import load_raw
from data_cleaning import clean
from freight_analysis import price
from scenario_analysis import run_all
from visualizations import make_charts

def main(path, outdir="results"):
    out = Path(outdir); out.mkdir(exist_ok=True)
    data, log = clean(load_raw(path))
    fr = price(data["OrderList"], data["FreightRates"])
    extra = fr[fr.status.isin(["NO_WEIGHT_BAND", "AMBIGUOUS"])]
    extra = pd.DataFrame(dict(sheet="OrderList", excel_row=extra.excel_row, key=extra.order_key,
            issue=extra.status, action=extra.status.map({
            "AMBIGUOUS": "Lower charge primary; upper bound kept",
            "NO_WEIGHT_BAND": "Unpriced; still allocated"}), status="Open"))
    pd.concat([log, extra]).to_csv(out/"exception_report.csv", index=False)
    fr.to_csv(out/"freight_pricing.csv", index=False)
    table, util, sens, seeds, outs, elig = run_all(data)
    table.to_csv(out/"scenarios.csv", index=False)
    util.to_csv(out/"utilisation.csv")
    sens.to_csv(out/"sensitivity.csv", index=False)
    outs["S1 Baseline"][["order_key", "Plant Code", "plant", "qty", "cost"]].to_csv(out/"baseline_allocation.csv", index=False)
    make_charts(data, fr, table, util, sens, outs, elig, out)
    return data, fr, table, util, sens, seeds, outs, elig

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python main.py <workbook.xlsx> [output_dir]")
    r = main(*sys.argv[1:3])
    print(r[2].to_string(index=False)); print("Seed shortfalls:", min(r[5]), max(r[5]))
