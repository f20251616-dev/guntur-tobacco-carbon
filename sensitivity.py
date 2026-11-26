"""One-at-a-time sensitivity: move each key driver to its register low/high,
recalculate the workbook with LibreOffice, record NPV, and write the table
into a 'Sensitivity' sheet of the model.

Run after build_excel.py.
"""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.chart import BarChart, Reference

from src.params import load_register

ROOT = Path(__file__).resolve().parent
RECALC = sys.argv[1] if len(sys.argv) > 1 else "scripts/recalc.py"
MODEL = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "model" / "Guntur_Tobacco_Carbon_Model.xlsx"
DRIVERS = ["stalk_dm_t_ha", "price_biochar", "artisanal_discount", "biochar_c_content",
           "farmer_share", "stalk_handling_inr_t", "price_soil", "cover_seed_inr_ha",
           "adopt_y3", "price_tree", "neem_survival", "discount_rate"]
F = "Arial"


def find_rows(wb):
    ws = wb["Assumptions"]
    return {ws.cell(row=r, column=1).value: r for r in range(1, ws.max_row + 1)}


def summary_row(wb, label):
    ws = wb["Summary"]
    for r in range(1, ws.max_row + 1):
        if ws.cell(row=r, column=1).value == label:
            return r
    raise KeyError(label)


def npv_with(key, value, rows, npv_row):
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d) / "m.xlsx"
        shutil.copy(MODEL, tmp)
        wb = load_workbook(tmp)
        wb["Assumptions"].cell(row=rows[key], column=3).value = value
        wb.save(tmp)
        out = subprocess.run([sys.executable, RECALC, str(tmp), "120"], capture_output=True, text=True)
        status = json.loads(out.stdout)
        assert status.get("status") == "success", status
        return load_workbook(tmp, data_only=True)["Summary"].cell(row=npv_row, column=2).value


def main():
    reg = {r["key"]: r for r in load_register()}
    wb = load_workbook(MODEL)
    rows = find_rows(wb)
    npv_row = summary_row(wb, "NPV, carbon-funded")
    base = load_workbook(MODEL, data_only=True)["Summary"].cell(row=npv_row, column=2).value
    res = []
    for k in DRIVERS:
        lo, hi = reg[k]["low"], reg[k]["high"]
        res.append((k, reg[k]["parameter"], reg[k]["unit"], lo, reg[k]["value"], hi,
                    npv_with(k, lo, rows, npv_row), npv_with(k, hi, rows, npv_row)))
        print(k, res[-1][-2:])
    res.sort(key=lambda x: abs(x[7] - x[6]), reverse=True)

    if "Sensitivity" in wb.sheetnames:
        del wb["Sensitivity"]
    ws = wb.create_sheet("Sensitivity", wb.sheetnames.index("CashFlow") + 1)
    ws["A1"] = "Sensitivity: NPV (carbon-funded, USD) with each driver at its low / high value"
    ws["A1"].font = Font(name=F, bold=True, size=14)
    ws["A2"] = (f"Base NPV: {base:,.0f} USD. Values computed by sensitivity.py (one driver at a time, "
                "workbook recalculated); re-run it after changing assumptions. Ranges from Assumptions Low/High.")
    ws["A2"].font = Font(name=F, italic=True)
    hdr = ["Driver", "Unit", "Low", "Base", "High", "NPV at low", "NPV at high", "Swing"]
    for j, h in enumerate(hdr, 1):
        c = ws.cell(row=4, column=j, value=h)
        c.font = Font(name=F, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F4E78")
    for i, (k, name, unit, lo, val, hi, n_lo, n_hi) in enumerate(res):
        r = 5 + i
        vals = [name, unit, lo, val, hi, n_lo, n_hi, abs(n_hi - n_lo)]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=r, column=j, value=v)
            c.font = Font(name=F, color="0000FF" if j >= 3 else "000000")
            c.number_format = '$#,##0;($#,##0);"-"' if j >= 6 else "General"
    ws.column_dimensions["A"].width = 58
    ws.column_dimensions["B"].width = 14
    for col in "CDEFGH":
        ws.column_dimensions[col].width = 14
    ch = BarChart()
    ch.type = "bar"
    ch.title = "NPV swing by driver (USD)"
    ch.y_axis.title = "NPV (USD)"
    data = Reference(ws, min_col=6, max_col=7, min_row=4, max_row=4 + len(res))
    cats = Reference(ws, min_col=1, min_row=5, max_row=4 + len(res))
    ch.add_data(data, titles_from_data=True)
    ch.set_categories(cats)
    ch.roundedCorners = False
    ch.legend.overlay = False
    ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.x_axis.scaling.orientation = "maxMin"
    ch.height, ch.width = 11, 22
    ws.add_chart(ch, "J4")
    wb.save(MODEL)
    import json as _j
    _j.dump([dict(key=k, name=n, unit=u, low=lo, base=v, high=hi, npv_low=a, npv_high=b)
             for k, n, u, lo, v, hi, a, b in res] + [{"base_npv": base}],
            open(ROOT / "outputs" / f"sensitivity_{MODEL.stem}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
