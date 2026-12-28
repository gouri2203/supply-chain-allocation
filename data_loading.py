"""Load the seven sheets. Raw frames are never modified."""
from pathlib import Path
import pandas as pd

SHEETS = ["OrderList", "FreightRates", "WhCosts", "WhCapacities",
          "ProductsPerPlant", "PlantPorts", "VmiCustomers"]

def load_raw(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Workbook not found: {path}")
    book = pd.read_excel(path, sheet_name=None)
    missing = set(SHEETS) - set(book)
    if missing:
        raise ValueError(f"Missing sheets: {sorted(missing)}")
    return {name: book[name] for name in SHEETS}
