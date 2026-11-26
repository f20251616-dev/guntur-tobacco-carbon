"""Copy the S3 workbook to model/Guntur_Tobacco_Carbon_Project_Model.xlsx and add a
Scenario_Scoring sheet (weighted company / farmer / environment ranking).

Usage: python make_best_file.py   (then recalculate the output)
"""
from pathlib import Path
import json
import shutil

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "model" / "scenarios" / "S3_Scale_to_Burley_belt.xlsx"
OUT = ROOT / "model" / "Guntur_Tobacco_Carbon_Project_Model.xlsx"
WEIGHTS = [("Company (project NPV)", 1.5), ("Farmers (total paid to farmers, NPV)", 1.3),
           ("Environment (tonnes CO2e credited)", 1.15)]
F = "Arial"


def main():
    sc = json.load(open(ROOT / "outputs" / "scenarios.json"))
    shutil.copy(SRC, OUT)
    wb = load_workbook(OUT)
    ws = wb.create_sheet("Scenario_Scoring", 1)
    blue, plain, bold = Font(name=F, color="0000FF"), Font(name=F), Font(name=F, bold=True)
    hfont, hfill = Font(name=F, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E78")
    yellow = PatternFill("solid", fgColor="FFFF00")

    ws["A1"] = "Scenario scoring: which design is best for the company, farmers and the environment"
    ws["A1"].font = Font(name=F, bold=True, size=14)
    ws["A2"] = ("Inputs (blue) are each scenario workbook's own Summary results (model/scenarios/S0-S4). "
                "Each criterion is scaled 0-100 (worst scenario = 0, best = 100), then combined with the "
                "weights below. Change a weight and the ranking updates.")
    ws["A2"].font = Font(name=F, italic=True)
    ws["A2"].alignment = Alignment(wrap_text=True)
    ws.merge_cells("A2:L2")
    ws.row_dimensions[2].height = 32
    ws["A4"] = "Weights"
    ws["A4"].font = bold
    for i, (name, w) in enumerate(WEIGHTS):
        ws.cell(row=5 + i, column=1, value=name).font = plain
        c = ws.cell(row=5 + i, column=2, value=w)
        c.font, c.fill, c.number_format = blue, yellow, '0.00"x"'

    hdr = ["Scenario", "Design", "Farmers", "Project NPV (USD)", "Paid to farmers, NPV (USD)",
           "Farmer income (Rs/farmer/yr)", "Total VCUs (t CO2e)", "Company score", "Farmer score",
           "Environment score", "Weighted score", "Rank"]
    r0 = 10
    for j, h in enumerate(hdr, 1):
        c = ws.cell(row=r0, column=j, value=h)
        c.font, c.fill = hfont, hfill
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[r0].height = 32
    first, last = r0 + 1, r0 + len(sc)
    fmts = ["#,##0", '$#,##0;($#,##0);"-"', '$#,##0;($#,##0);"-"', "#,##0", "#,##0"]
    for i, s in enumerate(sc):
        r = first + i
        vals = [s["id"], s["name"], s["Farmers in project area"], s["NPV, carbon-funded"],
                s["Farmer payments (NPV)"], s["Average farmer income at full scale (INR/farmer/yr)"],
                s["Total VCUs"]]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=j, value=v)
            c.font = blue if j >= 3 else plain
            if j >= 3:
                c.number_format = fmts[j - 3]
        for j, col in zip((8, 9, 10), ("D", "E", "G")):
            rng = f"${col}${first}:${col}${last}"
            c = ws.cell(row=r, column=j,
                        value=f"=IFERROR(100*({col}{r}-MIN({rng}))/(MAX({rng})-MIN({rng})),0)")
            c.font, c.number_format = plain, "0.0"
        c = ws.cell(row=r, column=11, value=f"=(H{r}*$B$5+I{r}*$B$6+J{r}*$B$7)/SUM($B$5:$B$7)")
        c.font, c.number_format = bold, "0.0"
        ws.cell(row=r, column=12, value=f"=RANK(K{r},$K${first}:$K${last})").font = bold

    res = last + 2
    ws.cell(row=res, column=1, value="Results").font = bold
    items = [("Best for the company (highest project NPV)", "D"),
             ("Best for farmers (most paid to farmers in total)", "E"),
             ("Highest income per farmer (note: fewer farmers)", "F"),
             ("Best for the environment (most t CO2e credited)", "G"),
             ("OVERALL BEST (weighted score)", "K")]
    for i, (label, col) in enumerate(items):
        r = res + 1 + i
        rng = f"${col}${first}:${col}${last}"
        ws.cell(row=r, column=1, value=label).font = bold if "OVERALL" in label else plain
        c = ws.cell(row=r, column=2,
                    value=(f"=INDEX($A${first}:$A${last},MATCH(MAX({rng}),{rng},0))&\" - \"&"
                           f"INDEX($B${first}:$B${last},MATCH(MAX({rng}),{rng},0))"))
        c.font = bold if "OVERALL" in label else plain
        if "OVERALL" in label:
            c.fill = yellow
            ws.cell(row=r, column=1).fill = yellow
    notes = [
        "Farmer score uses total paid, not income per farmer: S0 pays each of 1,833 farmers more but loses money, so it cannot last;",
        "S3 pays 19,976 farmers a similar amount each and stays profitable. Income per farmer is shown for transparency.",
        "S4 credits the most carbon because it keeps the soil leg, but the soil leg lowers NPV and farmer payments.",
        "This workbook is the S3 model: every other sheet holds the full S3 calculation with live formulas.",
    ]
    for i, t in enumerate(notes):
        ws.cell(row=res + 8 + i, column=1, value=t).font = Font(name=F, italic=True, color="666666")
    for col, w in zip("ABCDEFGHIJKL", [46, 30, 10, 16, 18, 16, 14, 11, 11, 13, 12, 7]):
        ws.column_dimensions[col].width = w

    banner = wb["Summary"]["A3"]
    banner.value = ("OVERALL BEST DESIGN (S3): biochar + neem, farmers paid 75% of net revenue, four-district "
                    "Burley belt. See Scenario_Scoring for the weighted comparison.")
    banner.font = Font(name=F, bold=True, color="1F4E78")
    wb.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
