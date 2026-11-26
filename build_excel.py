"""Build model/Guntur_Tobacco_Carbon_Model.xlsx from the inputs register and
the environmental model outputs. Every calculation is an Excel formula that
points back to the Assumptions sheet; nothing is typed into formulas.

Run order:  python run_pipeline.py  ->  python build_excel.py
"""
from pathlib import Path
import csv

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment

from src.params import load_register

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "model" / "Guntur_Tobacco_Carbon_Model.xlsx"
Y = 20
C0 = 3                                  # first year column (C)
YC = [L(C0 + i) for i in range(Y)]       # C..V
TOT = L(C0 + Y)                          # W

F = "Arial"
BLUE = Font(name=F, color="0000FF")
BLACK = Font(name=F, color="000000")
GREEN = Font(name=F, color="008000")
BOLD = Font(name=F, bold=True)
H1 = Font(name=F, bold=True, size=14)
H2 = Font(name=F, bold=True, size=11, color="FFFFFF")
HFILL = PatternFill("solid", fgColor="1F4E78")
SUB = PatternFill("solid", fgColor="DDEBF7")
KEY = PatternFill("solid", fgColor="FFFF00")
THIN = Border(top=Side(style="thin", color="999999"))
USD = '$#,##0;($#,##0);"-"'
NUM = '#,##0;(#,##0);"-"'
DEC = '#,##0.00;(#,##0.00);"-"'
DEC3 = '0.000;(0.000);"-"'
PCT = '0.0%;(0.0%);"-"'

wb = Workbook()
A = {}                                   # key -> absolute Assumptions cell


def head(ws, row, text, ncol):
    for c in range(1, ncol + 1):
        ws.cell(row=row, column=c).fill = HFILL
    ws.cell(row=row, column=1, value=text).font = H2


def year_header(ws, row):
    ws.cell(row=row, column=1, value="Year").font = BOLD
    ws.cell(row=row, column=2, value="Unit").font = BOLD
    for i, col in enumerate(YC):
        c = ws[f"{col}{row}"]
        c.value = str(i + 1)
        c.font = BOLD
        c.alignment = Alignment(horizontal="center")
    ws[f"{TOT}{row}"] = "Total"
    ws[f"{TOT}{row}"].font = BOLD
    for c in range(1, C0 + Y + 1):
        ws.cell(row=row, column=c).fill = SUB


def line(ws, row, label, unit, fn, fmt=NUM, total=True, font=BLACK, total_fn=None):
    """Write a year row. fn(i, col) returns the formula for year i (0-based)."""
    ws.cell(row=row, column=1, value=label).font = BLACK
    ws.cell(row=row, column=2, value=unit).font = Font(name=F, color="808080")
    for i, col in enumerate(YC):
        c = ws[f"{col}{row}"]
        c.value = fn(i, col)
        c.font = font
        c.number_format = fmt
    if total:
        c = ws[f"{TOT}{row}"]
        c.value = total_fn or f"=SUM({YC[0]}{row}:{YC[-1]}{row})"
        c.font = BOLD
        c.number_format = fmt
    return row


def widths(ws, first=46, unit=14, rest=11):
    ws.column_dimensions["A"].width = first
    ws.column_dimensions["B"].width = unit
    for c in range(3, C0 + Y + 2):
        ws.column_dimensions[L(c)].width = rest
    ws.freeze_panes = "C1"


# =====================================================================
# Assumptions
# =====================================================================
wa = wb.active
wa.title = "Assumptions"
wa["A1"] = "Assumptions: every model input, with unit, range, status and source"
wa["A1"].font = H1
wa["A2"] = ("Single source of truth: data/inputs_register.csv in the repo. Blue = input you can "
            "change. Yellow = key driver. Black = calculated.")
wa["A2"].font = Font(name=F, italic=True)
hdr = ["Key", "Parameter", "Value", "Unit", "Low", "High", "Status", "Source"]
r = 4
for j, h in enumerate(hdr, 1):
    c = wa.cell(row=r, column=j, value=h)
    c.font = H2
    c.fill = HFILL
section = None
KEY_DRIVERS = {"stalk_dm_t_ha", "price_biochar", "biochar_c_content", "price_soil",
               "farmer_share", "adopt_y3", "artisanal_discount"}
for x in load_register():
    if x["section"] != section:
        r += 1
        section = x["section"]
        wa.cell(row=r, column=1, value=section).font = BOLD
        for j in range(1, 9):
            wa.cell(row=r, column=j).fill = SUB
    r += 1
    vals = [x["key"], x["parameter"], x["value"], x["unit"], x["low"], x["high"], x["status"], x["source"]]
    for j, v in enumerate(vals, 1):
        c = wa.cell(row=r, column=j, value=v)
        c.font = BLUE if j == 3 else BLACK
    if x["key"] in KEY_DRIVERS:
        wa.cell(row=r, column=3).fill = KEY
    fmt = (PCT if x["unit"].startswith("fraction") else "0" if x["unit"] in ("switch", "years")
           else ("0.00" if x["value"] < 10 else NUM))
    for j in (3, 5, 6):
        wa.cell(row=r, column=j).number_format = fmt
    A[x["key"]] = f"Assumptions!$C${r}"

# project scale from data/zones.csv
zones = [z for z in csv.DictReader(open(ROOT / "data" / "zones.csv", encoding="utf-8")) if z["include"] == "1"]
r += 2
wa.cell(row=r, column=1, value="Project scale (from data/zones.csv, included zones)").font = BOLD
for j in range(1, 9):
    wa.cell(row=r, column=j).fill = SUB
for key, label, unit, val in [
    ("zoneA_farmers", "Farmers in mapped Vinukonda area", "farmers", sum(float(z["farmers"]) for z in zones)),
    ("zoneA_acres", "Tobacco area in mapped Vinukonda area", "acres", sum(float(z["area_acres"]) for z in zones)),
]:
    r += 1
    for j, v in enumerate([key, label, val, unit, None, None, zones[0]["status"], zones[0]["source"]], 1):
        wa.cell(row=r, column=j, value=v).font = BLUE if j == 3 else BLACK
    wa.cell(row=r, column=3).number_format = NUM
    A[key] = f"Assumptions!$C${r}"

r += 2
wa.cell(row=r, column=1, value="Derived values (calculated, do not type over)").font = BOLD
for j in range(1, 9):
    wa.cell(row=r, column=j).fill = SUB
derived = [
    ("proj_farmers", "Farmers in project (per scale switch)", "farmers",
     f"=IF({A['scale_choice']}=2,{A['belt_farmers']},{A['zoneA_farmers']})", NUM),
    ("proj_acres", "Tobacco area in project (per scale switch)", "acres",
     f"=IF({A['scale_choice']}=2,{A['belt_acres']},{A['zoneA_acres']})", NUM),
    ("n_projects", "Verra projects (biochar + optional soil + optional trees)", "projects",
     f"=1+{A['include_soil']}+{A['include_trees']}", "0"),
    ("proj_ha", "Tobacco area in project", "ha", "={PA}/" + A['acres_per_ha'], NUM),
    ("trees_per_farm", "Surviving neem trees per farmer", "trees/farmer",
     f"={A['avg_farm_ha']}/{A['avg_field_ha']}*4*SQRT({A['avg_field_ha']}*10000)*{A['field_shape_factor']}"
     f"*{A['boundary_plantable_share']}/{A['neem_spacing_m']}*{A['neem_survival']}", DEC),
    ("biochar_factor", "Net t CO2 per t dry stalk (VM0044)", "t CO2/t stalk",
     f"={A['biochar_yield']}*{A['biochar_c_content']}*{A['biochar_permanence']}*44/12"
     f"*(1-{A['biochar_project_em_share']})*(1-{A['biochar_buffer']})", "0.0000"),
    ("biochar_rate", "Biochar applied back per ha", "t/ha",
     f"={A['stalk_dm_t_ha']}*{A['stalk_collection_rate']}*{A['biochar_yield']}", "0.000"),
    ("n2o_per_ha", "Net project N2O from green manure", "t CO2e/ha/yr",
     f"=({A['gm_n_kg_ha']}-{A['synth_n_cut_kg_ha']})*{A['n2o_ef']}*44/28*{A['gwp_n2o']}/1000", "0.000"),
    ("price_biochar_net", "Biochar price after artisanal discount", "USD/t",
     f"={A['price_biochar']}*(1-{A['artisanal_discount']})", DEC),
]
for key, label, unit, formula, fmt in derived:
    formula = formula.replace("{PA}", A.get("proj_acres", "")).replace("{PF}", A.get("proj_farmers", ""))
    r += 1
    wa.cell(row=r, column=1, value=key).font = BLACK
    wa.cell(row=r, column=2, value=label).font = BLACK
    c = wa.cell(row=r, column=3, value=formula)
    c.font = BLACK
    c.number_format = fmt
    wa.cell(row=r, column=4, value=unit).font = BLACK
    wa.cell(row=r, column=7, value="Calculated").font = BLACK
    A[key] = f"Assumptions!$C${r}"
for col, w in zip("ABCDEFGH", [24, 52, 12, 16, 10, 10, 20, 90]):
    wa.column_dimensions[col].width = w
wa.freeze_panes = "A5"

# =====================================================================
# Env_Curves (from Python)
# =====================================================================
we = wb.create_sheet("Env_Curves")
we["A1"] = "Environmental model outputs per unit (from run_pipeline.py, outputs/env_curves.csv)"
we["A1"].font = H1
we["A2"] = ("Values, not formulas: produced by the Python RothC (soil) and Chapman-Richards (neem) models. "
            "Re-run run_pipeline.py then build_excel.py to refresh.")
we["A2"].font = Font(name=F, italic=True)
cols = ["Year / age", "Soil P10 (t CO2/ha/yr)", "Soil P50 (t CO2/ha/yr)", "Soil P90 (t CO2/ha/yr)",
        "Neem stock (t CO2/tree)", "Neem increment (t CO2/tree/yr)"]
for j, h in enumerate(cols, 1):
    c = we.cell(row=4, column=j, value=h)
    c.font = H2
    c.fill = HFILL
    c.alignment = Alignment(wrap_text=True)
env = list(csv.DictReader(open(ROOT / "outputs" / "env_curves.csv")))
for i, x in enumerate(env):
    row = 5 + i
    for j, k in enumerate(["year", "soil_tco2_ha_p10", "soil_tco2_ha_p50", "soil_tco2_ha_p90",
                           "neem_stock_tco2_tree", "neem_inc_tco2_tree"], 1):
        c = we.cell(row=row, column=j, value=float(x[k]) if j > 1 else int(x[k]))
        c.font = BLUE
        c.number_format = "0.0000" if j > 1 else "0"
SOIL_RANGE = "Env_Curves!$C$5:$C$24"
SOIL_P10 = "Env_Curves!$B$5:$B$24"
SOIL_P90 = "Env_Curves!$D$5:$D$24"
NEEM_INC = "Env_Curves!$F$5:$F$24"
we["H4"] = "Soil curve used in Credits"
we["H4"].font = BOLD
we["H5"] = "P50"
we["H5"].font = BLUE
we["H5"].fill = KEY
we["H6"] = "Type P10, P50 or P90"
we["H6"].font = Font(name=F, italic=True, color="808080")
summ = {x["metric"]: x["value"] for x in csv.DictReader(open(ROOT / "outputs" / "env_summary.csv"))}
we["H8"] = "Python biochar factor (for check)"
we["H8"].font = BOLD
we["H9"] = float(summ["biochar_tco2_per_t_stalk"])
we["H9"].font = BLUE
we["H9"].number_format = "0.0000"
we["H10"] = "Python trees per farmer (for check)"
we["H10"].font = BOLD
we["H11"] = float(summ["trees_per_farm"])
we["H11"].font = BLUE
we["H11"].number_format = "0.00"
for col, w in zip("ABCDEFGH", [10, 16, 16, 16, 16, 18, 2, 34]):
    we.column_dimensions[col].width = w
CURVE_PICK = "Env_Curves!$H$5"
CURVE = (f'IF({CURVE_PICK}="P10",{SOIL_P10},IF({CURVE_PICK}="P90",{SOIL_P90},{SOIL_RANGE}))')

# =====================================================================
# Activity
# =====================================================================
wt = wb.create_sheet("Activity")
widths(wt)
wt["A1"] = "Activity: farmers, area, stalk, kilns, trees, samples by year"
wt["A1"].font = H1
year_header(wt, 3)
YR = "$3"  # year header row (text): use VALUE()


def yr(col):
    return f"VALUE({col}$3)"


R = {}
row = 4
R["share"] = line(wt, row, "Share of farmers enrolled", "fraction",
                  lambda i, c: f"=IF({yr(c)}=1,{A['adopt_y1']},IF({yr(c)}=2,{A['adopt_y2']},{A['adopt_y3']}))",
                  PCT, total=False)
row += 1
R["farmers"] = line(wt, row, "Farmers enrolled", "farmers",
                    lambda i, c: f"={A['proj_farmers']}*{c}{R['share']}", NUM, total=False)
row += 1
R["area"] = line(wt, row, "Tobacco area enrolled", "ha",
                 lambda i, c: f"={A['proj_ha']}*{c}{R['share']}", NUM, total=False)
row += 2
R["cover"] = line(wt, row, "Cover-crop area (VM0042)", "ha",
                  lambda i, c: f"={c}{R['area']}*{A['soil_cover_adoption']}*{A['include_soil']}", NUM, total=False)
row += 1
R["cover_new"] = line(wt, row, "New cover-crop area this year (cohort)", "ha",
                      lambda i, c: f"={c}{R['cover']}" if i == 0 else f"={c}{R['cover']}-{YC[i-1]}{R['cover']}",
                      NUM)
row += 1
R["samples"] = line(wt, row, "Soil samples (baseline for new area + remeasurement)", "samples",
                    lambda i, c: (f"=ROUNDUP({c}{R['cover_new']}/{A['soil_sample_density']},0)"
                                  f"+IF(MOD({yr(c)},{A['soil_verif_years']})=0,"
                                  f"ROUNDUP({c}{R['cover']}/{A['soil_sample_density']},0),0)"), NUM)
row += 2
R["stalk"] = line(wt, row, "Dry stalk collected (VM0044)", "t",
                  lambda i, c: f"={c}{R['area']}*{A['stalk_dm_t_ha']}*{A['stalk_collection_rate']}", NUM)
row += 1
R["biochar"] = line(wt, row, "Biochar produced", "t",
                    lambda i, c: f"={c}{R['stalk']}*{A['biochar_yield']}", NUM)
row += 1
R["kilns"] = line(wt, row, "Kilns in operation", "kilns",
                  lambda i, c: f"=ROUNDUP({c}{R['stalk']}/{A['kiln_capacity_t']},0)", NUM, total=False)
row += 1
R["kilns_new"] = line(wt, row, "Kilns bought (expansion + replacement)", "kilns",
                      lambda i, c: (f"=MAX(0,{c}{R['kilns']}-{'0' if i == 0 else YC[i-1] + str(R['kilns'])})"
                                    f"+IF({yr(c)}>{A['kiln_life_years']},"
                                    f"INDEX(${YC[0]}{row}:${YC[-1]}{row},{yr(c)}-{A['kiln_life_years']}),0)"),
                      NUM)
row += 2
R["trees"] = line(wt, row, "Surviving neem trees (VM0047)", "trees",
                  lambda i, c: f"={c}{R['farmers']}*{A['trees_per_farm']}*{A['include_trees']}", NUM, total=False)
row += 1
R["trees_new"] = line(wt, row, "New surviving trees this year (cohort)", "trees",
                      lambda i, c: f"={c}{R['trees']}" if i == 0 else f"={c}{R['trees']}-{YC[i-1]}{R['trees']}",
                      NUM)
row += 1
R["saplings"] = line(wt, row, "Saplings planted (before mortality)", "saplings",
                     lambda i, c: f"={c}{R['trees_new']}/{A['neem_survival']}", NUM)
row += 1
R["trees_young"] = line(wt, row, "Trees in years 1-3 after planting (need maintenance)", "trees",
                        lambda i, c: (f"=SUM(INDEX(${YC[0]}{R['saplings']}:${YC[-1]}{R['saplings']},"
                                      f"MAX(1,{yr(c)}-2)):{c}{R['saplings']})"), NUM, total=False)
row += 2
R["officers"] = line(wt, row, "Field officers", "people",
                     lambda i, c: f"=ROUNDUP({c}{R['farmers']}/{A['farmers_per_officer']},0)", NUM, total=False)

# =====================================================================
# Credits
# =====================================================================
wc = wb.create_sheet("Credits")
widths(wc)
wc["A1"] = "Credits: gross removals, deductions, and issued VCUs by methodology (t CO2e)"
wc["A1"].font = H1
year_header(wc, 3)
K = {}
row = 4
head(wc, row, "VM0044 Biochar (verified and issued every year)", C0 + Y)
row += 1
K["bc_net"] = line(wc, row, "Net removals (after project emissions and buffer)", "t CO2e",
                   lambda i, c: f"=Activity!{c}{R['stalk']}*{A['biochar_factor']}", NUM)
row += 1
K["bc_iss"] = line(wc, row, "VCUs issued", "VCU", lambda i, c: f"={c}{K['bc_net']}", NUM)

row += 2
head(wc, row, "VM0042 Soil carbon (cohort method: each year's new area follows the soil curve)", C0 + Y)
row += 1
cohort_top = row + 1
wc.cell(row=row, column=1, value="Cohort matrix: rows = year area enrolled, columns = calendar year").font = Font(name=F, italic=True)
for k in range(Y):
    rr = cohort_top + k
    wc.cell(row=rr, column=1, value=f"  Area enrolled in year {k + 1}").font = BLACK
    wc.cell(row=rr, column=2, value="t CO2e").font = Font(name=F, color="808080")
    for i, c in enumerate(YC):
        if i < k:
            wc[f"{c}{rr}"] = 0
            wc[f"{c}{rr}"].font = BLACK
        else:
            wc[f"{c}{rr}"] = f"=Activity!${YC[k]}${R['cover_new']}*INDEX({CURVE},{i - k + 1})"
            wc[f"{c}{rr}"].font = BLACK
        wc[f"{c}{rr}"].number_format = NUM
    wc.row_dimensions[rr].outlineLevel = 1
row = cohort_top + Y
K["soil_gross"] = line(wc, row, "Gross SOC removals", "t CO2e",
                       lambda i, c: f"=SUM({c}{cohort_top}:{c}{cohort_top + Y - 1})", NUM)
row += 1
K["soil_n2o"] = line(wc, row, "Less: project N2O from green manure", "t CO2e",
                     lambda i, c: f"=-Activity!{c}{R['cover']}*{A['n2o_per_ha']}", NUM)
row += 1
K["soil_net"] = line(wc, row, "Net after uncertainty and buffer deductions", "t CO2e",
                     lambda i, c: (f"=MAX(0,{c}{K['soil_gross']}+{c}{K['soil_n2o']})"
                                   f"*(1-{A['soil_uncertainty']})*(1-{A['soil_buffer']})"), NUM)
row += 1
K["soil_iss"] = line(wc, row, "VCUs issued (at each verification)", "VCU",
                     lambda i, c: (f"=IF(MOD({yr(c)},{A['soil_verif_years']})=0,"
                                   f"SUM(INDEX(${YC[0]}{K['soil_net']}:${YC[-1]}{K['soil_net']},"
                                   f"{yr(c)}-{A['soil_verif_years']}+1):{c}{K['soil_net']}),0)"), NUM)

row += 2
head(wc, row, "VM0047 Neem boundary trees (census method, cohort by planting year)", C0 + Y)
row += 1
tc_top = row + 1
wc.cell(row=row, column=1, value="Cohort matrix: rows = planting year, columns = calendar year").font = Font(name=F, italic=True)
for k in range(Y):
    rr = tc_top + k
    wc.cell(row=rr, column=1, value=f"  Trees planted in year {k + 1}").font = BLACK
    wc.cell(row=rr, column=2, value="t CO2e").font = Font(name=F, color="808080")
    for i, c in enumerate(YC):
        if i < k:
            wc[f"{c}{rr}"] = 0
        else:
            wc[f"{c}{rr}"] = f"=Activity!${YC[k]}${R['trees_new']}*INDEX({NEEM_INC},{i - k + 1})"
        wc[f"{c}{rr}"].font = BLACK
        wc[f"{c}{rr}"].number_format = NUM
    wc.row_dimensions[rr].outlineLevel = 1
row = tc_top + Y
K["tree_gross"] = line(wc, row, "Gross tree removals", "t CO2e",
                       lambda i, c: f"=SUM({c}{tc_top}:{c}{tc_top + Y - 1})", NUM)
row += 1
K["tree_net"] = line(wc, row, "Net after uncertainty and buffer deductions", "t CO2e",
                     lambda i, c: f"={c}{K['tree_gross']}*(1-{A['tree_uncertainty']})*(1-{A['tree_buffer']})", NUM)
row += 1
K["tree_iss"] = line(wc, row, "VCUs issued (at each verification)", "VCU",
                     lambda i, c: (f"=IF(MOD({yr(c)},{A['soil_verif_years']})=0,"
                                   f"SUM(INDEX(${YC[0]}{K['tree_net']}:${YC[-1]}{K['tree_net']},"
                                   f"{yr(c)}-{A['soil_verif_years']}+1):{c}{K['tree_net']}),0)"), NUM)
row += 2
head(wc, row, "Portfolio", C0 + Y)
row += 1
K["tot_iss"] = line(wc, row, "Total VCUs issued", "VCU",
                    lambda i, c: f"={c}{K['bc_iss']}+{c}{K['soil_iss']}+{c}{K['tree_iss']}", NUM)
for c in range(1, C0 + Y + 1):
    wc.cell(row=row, column=c).font = BOLD
    wc.cell(row=row, column=c).border = THIN
wc.sheet_properties.outlinePr.summaryBelow = False

# =====================================================================
# CashFlow (USD)
# =====================================================================
wf = wb.create_sheet("CashFlow")
widths(wf)
wf["A1"] = "Cash flow (USD): revenue, farmer payments, costs, NPV"
wf["A1"].font = H1
year_header(wf, 3)
FX = A["fx_inr_usd"]
V = {}
row = 4


def esc(c):
    return f"(1+{A['price_escalation']})^({yr(c)}-1)"


head(wf, row, "Revenue", C0 + Y)
row += 1
V["rev_bc"] = line(wf, row, "Biochar VCUs x price", "USD",
                   lambda i, c: f"=Credits!{c}{K['bc_iss']}*{A['price_biochar_net']}*{esc(c)}", USD)
row += 1
V["rev_soil"] = line(wf, row, "Soil VCUs x price", "USD",
                     lambda i, c: f"=Credits!{c}{K['soil_iss']}*{A['price_soil']}*{esc(c)}", USD)
row += 1
V["rev_tree"] = line(wf, row, "Tree VCUs x price", "USD",
                     lambda i, c: f"=Credits!{c}{K['tree_iss']}*{A['price_tree']}*{esc(c)}", USD)
row += 1
V["rev"] = line(wf, row, "Gross carbon revenue", "USD",
                lambda i, c: f"=SUM({c}{V['rev_bc']}:{c}{V['rev_tree']})", USD)
row += 1
V["farmer"] = row
FARMER_ROW = row
row += 0

row += 2
head(wf, row, "Direct costs: biochar (VM0044)", C0 + Y)
row += 1
V["c_kiln"] = line(wf, row, "Kilns (capex)", "USD",
                   lambda i, c: f"=-Activity!{c}{R['kilns_new']}*{A['kiln_capex_inr']}/{FX}", USD)
row += 1
V["c_stalk"] = line(wf, row, "Stalk collection, pyrolysis, spreading", "USD",
                    lambda i, c: f"=-Activity!{c}{R['stalk']}*{A['stalk_handling_inr_t']}/{FX}", USD)
row += 1
V["c_lab"] = line(wf, row, "Biochar lab tests", "USD",
                  lambda i, c: f"=-Activity!{c}{R['kilns']}*{A['biochar_lab_inr']}/{FX}", USD)
row += 1
V["c_bc_ver"] = line(wf, row, "Verification (VVB + Verra review)", "USD",
                     lambda i, c: f"=-({A['verification_usd']}+{A['verra_verif_review_usd']})", USD)
row += 1
V["d_bc"] = line(wf, row, "Total biochar direct costs", "USD",
                 lambda i, c: f"=SUM({c}{V['c_kiln']}:{c}{V['c_bc_ver']})", USD)

row += 2
head(wf, row, "Direct costs: soil carbon (VM0042)", C0 + Y)
row += 1
V["c_seed"] = line(wf, row, "Cover-crop seed", "USD",
                   lambda i, c: f"=-Activity!{c}{R['cover']}*{A['cover_seed_inr_ha']}/{FX}", USD)
row += 1
V["c_samp"] = line(wf, row, "Soil sampling and lab", "USD",
                   lambda i, c: f"=-Activity!{c}{R['samples']}*{A['soil_sample_inr']}/{FX}", USD)
row += 1
V["c_soil_ver"] = line(wf, row, "Verification (in verification years)", "USD",
                       lambda i, c: (f"=-IF(MOD({yr(c)},{A['soil_verif_years']})=0,"
                                     f"{A['verification_usd']}+{A['verra_verif_review_usd']},0)*"+A['include_soil']), USD)
row += 1
V["d_soil"] = line(wf, row, "Total soil direct costs", "USD",
                   lambda i, c: f"=SUM({c}{V['c_seed']}:{c}{V['c_soil_ver']})", USD)

row += 2
head(wf, row, "Direct costs: neem trees (VM0047)", C0 + Y)
row += 1
V["c_sap"] = line(wf, row, "Saplings and planting", "USD",
                  lambda i, c: f"=-Activity!{c}{R['saplings']}*{A['sapling_inr']}/{FX}", USD)
row += 1
V["c_maint"] = line(wf, row, "Maintenance (years 1-3 after planting)", "USD",
                    lambda i, c: f"=-Activity!{c}{R['trees_young']}*{A['tree_maint_inr']}/{FX}", USD)
row += 1
V["c_tree_ver"] = line(wf, row, "Verification (in verification years)", "USD",
                       lambda i, c: (f"=-IF(MOD({yr(c)},{A['soil_verif_years']})=0,"
                                     f"{A['verification_usd']}+{A['verra_verif_review_usd']},0)*"+A['include_trees']), USD)
row += 1
V["d_tree"] = line(wf, row, "Total tree direct costs", "USD",
                   lambda i, c: f"=SUM({c}{V['c_sap']}:{c}{V['c_tree_ver']})", USD)

row += 2
head(wf, row, "Shared costs", C0 + Y)
row += 1
V["c_setup"] = line(wf, row, "Project setup per Verra project (PDD, validation, listing, registration)", "USD",
                    lambda i, c: (f"=-IF({yr(c)}=1,{A['n_projects']}*({A['pdd_usd']}+{A['validation_usd']}"
                                  f"+{A['verra_listing_usd']}+{A['verra_registration_usd']}),0)"), USD)
row += 1
V["c_staff"] = line(wf, row, "Field officers", "USD",
                    lambda i, c: f"=-Activity!{c}{R['officers']}*{A['field_officer_inr']}/{FX}", USD)
row += 1
V["c_rs"] = line(wf, row, "Remote sensing / digital MRV", "USD",
                 lambda i, c: f"=-{A['remote_sensing_usd']}", USD)
row += 1
V["c_acct"] = line(wf, row, "Verra registry account", "USD",
                   lambda i, c: f"=-{A['verra_account_usd']}", USD)
row += 1
V["c_levy"] = line(wf, row, "Verra issuance levy", "USD",
                   lambda i, c: f"=-Credits!{c}{K['tot_iss']}*{A['verra_levy_usd']}", USD)
row += 1
V["d_shared"] = line(wf, row, "Total shared costs", "USD",
                     lambda i, c: f"=SUM({c}{V['c_setup']}:{c}{V['c_levy']})", USD)

row += 2
head(wf, row, "Farmer payments", C0 + Y)
row += 1
V["value"] = line(wf, row, "Net value before farmer payments (revenue less all costs)", "USD",
                  lambda i, c: (f"={c}{V['rev']}+{c}{V['d_bc']}+{c}{V['d_soil']}"
                                f"+{c}{V['d_tree']}+{c}{V['d_shared']}"), USD)
row += 1
V["cum_value"] = line(wf, row, "Cumulative net value (before farmer payments)", "USD",
                      lambda i, c: f"={c}{V['value']}" if i == 0 else f"={YC[i-1]}{row}+{c}{V['value']}",
                      USD, total=False)
row += 1
V["be_value"] = line(wf, row, "Payback helper (year if cumulative value >= 0)", "year",
                     lambda i, c: f"=IF({c}{V['cum_value']}>=0,{yr(c)},99)", "0", total=False)
line(wf, FARMER_ROW, "Less: farmer payments (basis per Assumptions switch)", "USD",
     lambda i, c: (f"=-IF({A['farmer_share_basis']}=2,MAX(0,{c}{V['value']})*{A['farmer_share_net']},"
                   f"{c}{V['rev']}*{A['farmer_share']})"), USD)
row += 2
head(wf, row, "Net cash flow", C0 + Y)
row += 1
V["ncf"] = line(wf, row, "Net cash flow to project", "USD",
                lambda i, c: (f"={c}{V['rev']}+{c}{V['farmer']}+{c}{V['d_bc']}+{c}{V['d_soil']}"
                              f"+{c}{V['d_tree']}+{c}{V['d_shared']}"), USD)
for cc in range(1, C0 + Y + 1):
    wf.cell(row=row, column=cc).font = BOLD
row += 1
V["df"] = line(wf, row, "Discount factor (end of year)", "x",
               lambda i, c: f"=1/(1+{A['discount_rate']})^{yr(c)}", "0.000", total=False)
row += 1
V["cum"] = line(wf, row, "Cumulative net cash flow", "USD",
                lambda i, c: f"={c}{V['ncf']}" if i == 0 else f"={YC[i-1]}{row}+{c}{V['ncf']}", USD, total=False)
row += 1
V["be"] = line(wf, row, "Break-even helper (year if cumulative >= 0)", "year",
               lambda i, c: f"=IF({c}{V['cum']}>=0,{yr(c)},99)", "0", total=False)

# contribution by methodology (direct margin after farmer share)
row += 2
head(wf, row, "Margin by methodology (revenue less direct costs, before farmer payments)", C0 + Y)
row += 1
V["m_bc"] = line(wf, row, "Biochar margin", "USD",
                 lambda i, c: f"={c}{V['rev_bc']}+{c}{V['d_bc']}", USD)
row += 1
V["m_soil"] = line(wf, row, "Soil margin", "USD",
                   lambda i, c: f"={c}{V['rev_soil']}+{c}{V['d_soil']}", USD)
row += 1
V["m_tree"] = line(wf, row, "Tree margin", "USD",
                   lambda i, c: f"={c}{V['rev_tree']}+{c}{V['d_tree']}", USD)

# CSR scenario rows
row += 2
head(wf, row, "GPIL CSR-funded scenario: GPIL pays setup + kilns + saplings as CSR grant", C0 + Y)
row += 1
V["csr"] = line(wf, row, "CSR grant from GPIL", "USD",
                lambda i, c: f"=-({c}{V['c_setup']}+{c}{V['c_kiln']}+{c}{V['c_sap']})", USD)
row += 1
V["ncf_csr"] = line(wf, row, "Net cash flow with CSR grant", "USD",
                    lambda i, c: f"={c}{V['ncf']}+{c}{V['csr']}", USD)
row += 1
V["fpf"] = line(wf, row, "Farmer income per enrolled farmer", "USD/farmer",
                lambda i, c: f"=IFERROR(-{c}{V['farmer']}/Activity!{c}{R['farmers']},0)", USD, total=False)

# =====================================================================
# Summary (results first, on the Cover sheet)
# =====================================================================
ws = wb.create_sheet("Summary", 0)
ws["A1"] = "Guntur-Region Tobacco Farms: Carbon Project Model (Verra VM0044 + VM0042 + VM0047)"
ws["A1"].font = H1
ws["A2"] = ("Vinukonda area, Andhra Pradesh. 20-year crediting. Biochar from tobacco stalks, kharif green-manure "
            "soil carbon, neem trees on field edges. Built for a GPIL CSR discussion. All figures are model "
            "estimates; see Assumptions for status and sources.")
ws["A2"].font = Font(name=F, italic=True)
ws["A2"].alignment = Alignment(wrap_text=True)
ws.merge_cells("A2:D2")
ws.row_dimensions[2].height = 45
rng = lambda rr, sh="CashFlow": f"{sh}!${YC[0]}${rr}:${YC[-1]}${rr}"
S = {}
items = [
    ("Scale", None, None),
    ("Farmers in project area", f"={A['proj_farmers']}", NUM),
    ("Tobacco area (ha)", f"={A['proj_ha']}", NUM),
    ("Farmers enrolled at full scale", f"=MAX({rng(R['farmers'], 'Activity')})", NUM),
    ("Credits (20 years, t CO2e issued)", None, None),
    ("Biochar (VM0044)", f"=SUM({rng(K['bc_iss'], 'Credits')})", NUM),
    ("Soil carbon (VM0042)", f"=SUM({rng(K['soil_iss'], 'Credits')})", NUM),
    ("Neem trees (VM0047)", f"=SUM({rng(K['tree_iss'], 'Credits')})", NUM),
    ("Total VCUs", f"=SUM({rng(K['tot_iss'], 'Credits')})", NUM),
    ("Average VCUs per year", f"=SUM({rng(K['tot_iss'], 'Credits')})/{Y}", NUM),
    ("Investment and payout (20 years, USD, ignoring who pays)", None, None),
    ("Upfront investment (kilns, saplings, Verra setup)",
     f"=-(SUM({rng(V['c_kiln'])})+SUM({rng(V['c_sap'])})+SUM({rng(V['c_setup'])}))", USD),
    ("Running costs (labour, seed, tests, staff, verification, fees)", None, USD),
    ("Total investment", f"=-(SUM({rng(V['d_bc'])})+SUM({rng(V['d_soil'])})+SUM({rng(V['d_tree'])})+SUM({rng(V['d_shared'])}))", USD),
    ("Year-1 spend", f"=-(CashFlow!${YC[0]}${V['d_bc']}+CashFlow!${YC[0]}${V['d_soil']}+CashFlow!${YC[0]}${V['d_tree']}+CashFlow!${YC[0]}${V['d_shared']})", USD),
    ("Peak cash needed before income catches up", f"=-MIN(0,MIN({rng(V['cum_value'])}))", USD),
    ("Total payout (carbon revenue)", f"=SUM({rng(V['rev'])})", USD),
    ("Net gain (payout - investment)", None, USD),
    ("Return per $1 invested", None, '$0.00'),
    ("Payback year (before farmer payments)", f"=IF(MIN({rng(V['be_value'])})=99,\"Not within 20 yrs\",MIN({rng(V['be_value'])}))", "0"),
    ("Finance (USD)", None, None),
    ("Gross carbon revenue (20 yrs)", f"=SUM({rng(V['rev'])})", USD),
    ("Paid to farmers (20 yrs)", f"=-SUM({rng(V['farmer'])})", USD),
    ("NPV, carbon-funded", f"=SUMPRODUCT({rng(V['ncf'])},{rng(V['df'])})", USD),
    ("IRR, carbon-funded (high when upfront cost is small; use NPV)", f"=IFERROR(IRR({rng(V['ncf'])}),\"n/a\")", PCT),
    ("Break-even year (cumulative cash >= 0)", f"=IF(MIN({rng(V['be'])})=99,\"Not within 20 yrs\",MIN({rng(V['be'])}))", "0"),
    ("NPV, with GPIL CSR grant", f"=SUMPRODUCT({rng(V['ncf_csr'])},{rng(V['df'])})", USD),
    ("GPIL CSR outlay (PV)", f"=SUMPRODUCT({rng(V['csr'])},{rng(V['df'])})", USD),
    ("Average farmer income at full scale (USD/farmer/yr)", f"=AVERAGE(CashFlow!${YC[2]}${V['fpf']}:${YC[-1]}${V['fpf']})", USD),
    ("Average farmer income at full scale (INR/farmer/yr)", None, NUM),
    ("Cost per VCU (PV costs / total VCUs)", None, '$#,##0.00'),
    ("NPV of value created, before farmer payments", None, None),
    ("Total net value (NPV)", f"=SUMPRODUCT({rng(V['value'])},{rng(V['df'])})", USD),
    ("Farmer payments (NPV)", f"=-SUMPRODUCT({rng(V['farmer'])},{rng(V['df'])})", USD),
    ("Biochar", f"=SUMPRODUCT({rng(V['m_bc'])},{rng(V['df'])})", USD),
    ("Soil carbon", f"=SUMPRODUCT({rng(V['m_soil'])},{rng(V['df'])})", USD),
    ("Neem trees", f"=SUMPRODUCT({rng(V['m_tree'])},{rng(V['df'])})", USD),
    ("Shared costs", f"=SUMPRODUCT({rng(V['d_shared'])},{rng(V['df'])})", USD),
]
rr = 4
for label, formula, fmt in items:
    if formula is None and fmt is None:
        rr += 1
        ws.cell(row=rr, column=1, value=label).font = BOLD
        ws.cell(row=rr, column=1).fill = SUB
        ws.cell(row=rr, column=2).fill = SUB
    else:
        ws.cell(row=rr, column=1, value=label).font = BLACK
        c = ws.cell(row=rr, column=2, value=formula)
        c.font = GREEN if formula and formula.startswith("=SUM(") else BLACK
        c.number_format = fmt
        S[label] = f"$B${rr}"
    rr += 1
ws[S["Running costs (labour, seed, tests, staff, verification, fees)"]] = \
    f"={S['Total investment']}-{S['Upfront investment (kilns, saplings, Verra setup)']}"
ws[S["Net gain (payout - investment)"]] = f"={S['Total payout (carbon revenue)']}-{S['Total investment']}"
ws[S["Return per $1 invested"]] = f"=IFERROR({S['Net gain (payout - investment)']}/{S['Total investment']},0)"
ws[S["Average farmer income at full scale (INR/farmer/yr)"]] = \
    f"={S['Average farmer income at full scale (USD/farmer/yr)']}*{A['fx_inr_usd']}"
pv_costs = "+".join(f"SUMPRODUCT({rng(V[k])},{rng(V['df'])})" for k in ("d_bc", "d_soil", "d_tree", "d_shared"))
ws[S["Cost per VCU (PV costs / total VCUs)"]] = f"=IFERROR(-({pv_costs})/{S['Total VCUs']},0)"
for k in ("NPV, carbon-funded", "Total VCUs", "Average farmer income at full scale (INR/farmer/yr)",
          "Total investment", "Total payout (carbon revenue)"):
    ws[S[k]].fill = KEY
    ws[S[k]].font = BOLD
ws.column_dimensions["A"].width = 64
ws.column_dimensions["B"].width = 20
ws.column_dimensions["C"].width = 4
ws.column_dimensions["D"].width = 60
notes = [
    "How to read this workbook",
    "Summary: results (this sheet).",
    "Assumptions: every input with unit, range, status (Sourced / Assumption / to collect) and source.",
    "Env_Curves: per-ha soil and per-tree neem removals from the Python model.",
    "Activity: farmers, area, stalk, kilns, trees, soil samples by year.",
    "Credits: removals, deductions and VCUs issued by methodology.",
    "CashFlow: revenue, farmer payments, costs, NPV, CSR scenario.",
    "Sensitivity: NPV when each key driver moves to its low/high value.",
    "Checks: automatic tie-outs; all should read OK.",
    "",
    "Colours: blue = input, yellow = key driver, black = formula, green = link.",
    "Change a blue value on Assumptions and every sheet updates.",
    "Soil curve: switch P10 / P50 / P90 in Env_Curves!H5.",
]
for i, t in enumerate(notes):
    c = ws.cell(row=4 + i, column=4, value=t)
    c.font = BOLD if i == 0 else Font(name=F)

# =====================================================================
# Checks
# =====================================================================
wk = wb.create_sheet("Checks")
wk["A1"] = "Checks: every row should read OK"
wk["A1"].font = H1
for j, h in enumerate(["Check", "Value A", "Value B", "Result"], 1):
    c = wk.cell(row=3, column=j, value=h)
    c.font = H2
    c.fill = HFILL
checks = [
    ("Total VCUs = biochar + soil + trees",
     f"=SUM({rng(K['tot_iss'], 'Credits')})",
     f"=SUM({rng(K['bc_iss'], 'Credits')})+SUM({rng(K['soil_iss'], 'Credits')})+SUM({rng(K['tree_iss'], 'Credits')})"),
    ("Soil VCUs issued = soil net removals (all verified by year 20)",
     f"=SUM({rng(K['soil_iss'], 'Credits')})", f"=SUM({rng(K['soil_net'], 'Credits')})"),
    ("Tree VCUs issued = tree net removals (all verified by year 20)",
     f"=SUM({rng(K['tree_iss'], 'Credits')})", f"=SUM({rng(K['tree_net'], 'Credits')})"),
    ("Gross revenue = sum of revenue by methodology",
     f"=SUM({rng(V['rev'])})", f"=SUM({rng(V['rev_bc'])})+SUM({rng(V['rev_soil'])})+SUM({rng(V['rev_tree'])})"),
    ("NPV = methodology margins + shared costs - farmer payments",
     f"=Summary!{S['NPV, carbon-funded']}",
     f"=Summary!{S['Biochar']}+Summary!{S['Soil carbon']}+Summary!{S['Neem trees']}+Summary!{S['Shared costs']}"
     f"-Summary!{S['Farmer payments (NPV)']}"),
    ("Excel biochar factor = Python biochar factor", f"={A['biochar_factor']}", "=Env_Curves!$H$9"),
    ("Excel trees per farmer = Python trees per farmer", f"={A['trees_per_farm']}", "=Env_Curves!$H$11"),
    ("Enrolled farmers never exceed project farmers",
     f"=MAX({rng(R['farmers'], 'Activity')})", f"={A['proj_farmers']}"),
    ("Biochar rate <= 0.9 t/ha (growth inhibition above, per field trial)", f"={A['biochar_rate']}", "0.9"),
    ("Adoption ramp is non-decreasing", f"={A['adopt_y2']}-{A['adopt_y1']}", f"={A['adopt_y3']}-{A['adopt_y2']}"),
]
for i, (label, a, b) in enumerate(checks):
    rr = 4 + i
    wk.cell(row=rr, column=1, value=label).font = BLACK
    wk.cell(row=rr, column=2, value=a).font = BLACK
    wk.cell(row=rr, column=3, value=b if b != "0.9" else 0.9).font = BLACK if b != "0.9" else BLUE
    for j in (2, 3):
        wk.cell(row=rr, column=j).number_format = "#,##0.0000"
    if label.startswith("Enrolled"):
        res = f'=IF(B{rr}<=C{rr}+0.001,"OK","CHECK")'
    elif label.startswith("Biochar rate"):
        res = f'=IF(B{rr}<=C{rr},"OK","CHECK")'
    elif label.startswith("Adoption"):
        res = f'=IF(AND(B{rr}>=0,C{rr}>=0),"OK","CHECK")'
    else:
        res = f'=IF(ABS(B{rr}-C{rr})<=MAX(0.001,ABS(C{rr})*0.0001),"OK","CHECK")'
    c = wk.cell(row=rr, column=4, value=res)
    c.font = BOLD
rr = 4 + len(checks) + 1
wk.cell(row=rr, column=1, value="All checks").font = BOLD
wk.cell(row=rr, column=4, value=f'=IF(COUNTIF(D4:D{rr - 2},"OK")={len(checks)},"ALL OK","FIX")').font = BOLD
wk.column_dimensions["A"].width = 66
for col in "BC":
    wk.column_dimensions[col].width = 18
wk.column_dimensions["D"].width = 10
SUMMARY_END = max(int(v.split("$")[-1]) for v in S.values())
ws.cell(row=SUMMARY_END + 2, column=1, value="Model checks").font = BOLD
ws.cell(row=SUMMARY_END + 2, column=2, value=f"=Checks!D{rr}").font = BOLD

OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print("saved", OUT)
print("summary cells", S)
