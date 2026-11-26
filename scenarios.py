"""Run design scenarios through the Excel model (LibreOffice recalc) and save
metrics + annual series to outputs/scenarios.json for charts and the
Scenarios sheet. Each scenario changes only documented design levers.

Usage: python scenarios.py <path-to-recalc.py>
"""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "model" / "Guntur_Tobacco_Carbon_Model.xlsx"
RECALC = sys.argv[1]

SCENARIOS = [
    ("S0", "Original design", {"include_soil": 1, "include_trees": 1, "farmer_share_basis": 1, "scale_choice": 1},
     "Three legs, farmers paid 50% of gross revenue, Vinukonda mapped area (1,833 farmers)."),
    ("S1", "Drop soil-carbon leg", {"include_soil": 0, "include_trees": 1, "farmer_share_basis": 1, "scale_choice": 1},
     "VM0042 removed: seed bill and soil sampling exceed soil credit revenue at $35/t."),
    ("S2", "+ Pay farmers on net revenue", {"include_soil": 0, "include_trees": 1, "farmer_share_basis": 2, "scale_choice": 1},
     "Farmers receive 75% of net revenue after costs, the structure Indian programmes already offer."),
    ("S3", "+ Scale to Burley belt", {"include_soil": 0, "include_trees": 1, "farmer_share_basis": 2, "scale_choice": 2},
     "Four districts, 19,976 Burley farmers (2025 statistics); fixed costs spread over 11x more farmers."),
    ("S4", "Belt, all three legs", {"include_soil": 1, "include_trees": 1, "farmer_share_basis": 2, "scale_choice": 2},
     "Tests whether scale rescues the soil leg."),
]
METRICS = ["Farmers in project area", "Total VCUs", "Biochar (VM0044)", "Soil carbon (VM0042)",
           "Neem trees (VM0047)", "Gross carbon revenue (20 yrs)", "Total net value (NPV)",
           "Farmer payments (NPV)", "NPV, carbon-funded", "IRR, carbon-funded (high when upfront cost is small; use NPV)",
           "Break-even year (cumulative cash >= 0)", "NPV, with GPIL CSR grant", "GPIL CSR outlay (PV)",
           "Average farmer income at full scale (INR/farmer/yr)", "Cost per VCU (PV costs / total VCUs)",
           "Biochar", "Soil carbon", "Neem trees", "Shared costs", "Total investment",
           "Total payout (carbon revenue)", "Net gain (payout - investment)", "Return per $1 invested",
           "Payback year (before farmer payments)", "Peak cash needed before income catches up"]
SERIES = {("Credits", "VCUs issued"): None, ("CashFlow", "Net cash flow to project"): None,
          ("CashFlow", "Cumulative net cash flow"): None}


def key_rows(ws):
    return {ws.cell(row=r, column=1).value: r for r in range(1, ws.max_row + 1)}


def run(levers):
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "m.xlsx"
        shutil.copy(MODEL, tmp)
        wb = load_workbook(tmp)
        rows = key_rows(wb["Assumptions"])
        for k, v in levers.items():
            wb["Assumptions"].cell(row=rows[k], column=3).value = v
        wb.save(tmp)
        st = json.loads(subprocess.run([sys.executable, RECALC, str(tmp), "120"],
                                       capture_output=True, text=True).stdout)
        assert st.get("status") == "success", st
        v = load_workbook(tmp, data_only=True)
        sm = {v["Summary"].cell(row=r, column=1).value: v["Summary"].cell(row=r, column=2).value
              for r in range(1, 60)}
        out = {m: sm[m] for m in METRICS}
        cr = v["Credits"]
        labels = [cr.cell(row=r, column=1).value for r in range(1, cr.max_row + 1)]
        # the three 'VCUs issued' rows appear in order biochar, soil, trees
        iss = [r + 1 for r, lab in enumerate(labels) if lab and lab.startswith("VCUs issued")]
        out["vcu_series"] = {name: [cr.cell(row=r, column=3 + i).value or 0 for i in range(20)]
                             for name, r in zip(["Biochar", "Soil carbon", "Neem trees"], iss)}
        cf = v["CashFlow"]
        cfl = key_rows(cf)
        out["ncf"] = [cf.cell(row=cfl["Net cash flow to project"], column=3 + i).value for i in range(20)]
        out["cum"] = [cf.cell(row=cfl["Cumulative net cash flow"], column=3 + i).value for i in range(20)]
        out["farmer_pay"] = [-(cf.cell(row=cfl["Less: farmer payments (basis per Assumptions switch)"],
                                       column=3 + i).value or 0) for i in range(20)]
        return out


def main():
    res = []
    for sid, name, levers, why in SCENARIOS:
        r = run(levers)
        r.update(id=sid, name=name, levers=levers, why=why)
        res.append(r)
        print(f"{sid} {name:32s} NPV {r['NPV, carbon-funded']:>12,.0f}  value {r['Total net value (NPV)']:>12,.0f}"
              f"  farmers {r['Farmers in project area']:>7,.0f}  INR/farmer/yr {r['Average farmer income at full scale (INR/farmer/yr)']:>8,.0f}"
              f"  IRR {r['IRR, carbon-funded (high when upfront cost is small; use NPV)']}")
    json.dump(res, open(ROOT / "outputs" / "scenarios.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
