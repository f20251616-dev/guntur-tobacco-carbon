"""Write one complete, recalculated Excel model per scenario to model/scenarios/.

Each file is the full model (all formulas live) with only the design-lever
switches on the Assumptions sheet changed, plus a banner on the Summary sheet.

Usage: python make_scenario_files.py <path-to-recalc.py>
"""
from pathlib import Path
import json
import shutil
import subprocess
import sys

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

from scenarios import SCENARIOS, key_rows

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "model" / "Guntur_Tobacco_Carbon_Model.xlsx"
OUTDIR = ROOT / "model" / "scenarios"
RECALC = sys.argv[1]
LEVER_NAMES = {"include_soil": "Soil leg (VM0042)", "include_trees": "Neem leg (VM0047)",
               "farmer_share_basis": "Farmer payment basis", "scale_choice": "Scale"}
LEVER_TEXT = {"include_soil": {1: "included", 0: "excluded"},
              "include_trees": {1: "included", 0: "excluded"},
              "farmer_share_basis": {1: "50% of gross revenue", 2: "75% of net revenue"},
              "scale_choice": {1: "Vinukonda mapped area", 2: "Four-district Burley belt"}}


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for old in OUTDIR.glob("*.xlsx"):
        old.unlink()
    for sid, name, levers, why in SCENARIOS:
        slug = name.replace("+ ", "").replace(",", "").replace(" ", "_")
        out = OUTDIR / f"{sid}_{slug}.xlsx"
        shutil.copy(MODEL, out)
        wb = load_workbook(out)
        rows = key_rows(wb["Assumptions"])
        for k, v in levers.items():
            c = wb["Assumptions"].cell(row=rows[k], column=3)
            c.value = v
            c.fill = PatternFill("solid", fgColor="FFFF00")
        if "Sensitivity" in wb.sheetnames:      # sensitivity was computed for the base file only
            del wb["Sensitivity"]
        ws = wb["Summary"]
        settings = "; ".join(f"{LEVER_NAMES[k]}: {LEVER_TEXT[k][v]}" for k, v in levers.items())
        ws["A3"] = f"Scenario {sid}: {name}. {why} Settings: {settings}."
        ws["A3"].font = Font(name="Arial", bold=True, color="1F4E78")
        wb.save(out)
        st = json.loads(subprocess.run([sys.executable, RECALC, str(out), "120"],
                                       capture_output=True, text=True).stdout)
        assert st.get("status") == "success" and st.get("total_errors") == 0, (out, st)
        v = load_workbook(out, data_only=True)
        checks = v["Checks"]
        allok = [checks.cell(row=r, column=4).value for r in range(1, 30)
                 if checks.cell(row=r, column=1).value == "All checks"][0]
        print(f"{out.name:50s} formulas={st['total_formulas']} errors=0 checks={allok}")


if __name__ == "__main__":
    main()
