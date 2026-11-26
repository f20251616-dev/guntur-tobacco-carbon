"""Professional static charts from outputs/scenarios.json and sensitivity JSON.

Palette (validated reference categorical slots): biochar = blue, soil = orange,
neem = aqua, fixed across every chart. Scenario comparisons use grey with one
blue accent on the recommended scenario. One y-axis per chart, recessive grid,
direct labels on the few values that carry the finding.
"""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREY, GREY_LIGHT, INK, INK2, GRID = "#9a9a9a", "#cfcfcf", "#191919", "#666666", "#e6e6e6"
RED = "#c0392b"
METHOD_COLOR = {"Biochar": BLUE, "Soil carbon": ORANGE, "Neem trees": AQUA}
fam = "Arial" if any("Arial" in f.name for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({
    "font.family": fam, "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "figure.dpi": 150, "savefig.dpi": 200, "savefig.bbox": "tight",
})
SRC = ("Source: Guntur tobacco carbon model (Verra VM0044/VM0047/VM0042), Sentinel-2 mapping 2024-25, "
       "2025 district Burley statistics. Model estimates, not verified credits.")

sc = json.load(open(ROOT / "outputs" / "scenarios.json"))
REC = "S3"


def title(ax, t, sub):
    ax.set_title(t, loc="left", fontsize=13, fontweight="bold", color=INK, pad=26)
    ax.text(0, 1.035, sub, transform=ax.transAxes, fontsize=9.5, color=INK2, va="bottom")


def footer(fig, extra=""):
    fig.text(0.01, -0.08, SRC + (" " + extra if extra else ""), fontsize=7.5, color=INK2, ha="left", wrap=True)


def musd(x):
    sign = "-" if x < 0 else ""
    x = abs(x)
    return f"{sign}${x / 1e6:,.2f}M" if x >= 1e6 else f"{sign}${x / 1e3:,.0f}k"


# 1. Project NPV by scenario ------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 4.6))
SHORT = {"S0": "Original\ndesign", "S1": "Drop soil\nleg", "S2": "+ Farmers paid\non net revenue",
         "S3": "+ Scale to\nBurley belt", "S4": "Belt with\nall three legs"}
labels = [f"{s['id']}\n{SHORT[s['id']]}" for s in sc]
vals = [s["NPV, carbon-funded"] for s in sc]
cols = [BLUE if s["id"] == REC else (GREY_LIGHT if v < 0 else GREY) for s, v in zip(sc, vals)]
bars = ax.bar(labels, vals, color=cols, width=0.62, edgecolor="white", linewidth=2)
ax.axhline(0, color=INK2, linewidth=1)
for b, v, s in zip(bars, vals, sc):
    y = v + (60_000 if v >= 0 else -60_000)
    ax.text(b.get_x() + b.get_width() / 2, y, musd(v), ha="center",
            va="bottom" if v >= 0 else "top", fontsize=10, color=INK,
            fontweight="bold" if s["id"] == REC else "normal")
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: musd(x) if x else "0"))
ax.set_ylabel("Project NPV at 10% (USD)")
ax.grid(axis="x", visible=False)
title(ax, "Scale and a net-revenue farmer split turn the project positive",
      f"20-year project NPV by design scenario; recommended {REC} in blue")
footer(fig)
fig.savefig(OUT / "01_npv_by_scenario.png")
plt.close(fig)

# 2. Value created and how it is split (recommended vs original) ------------
fig, ax = plt.subplots(figsize=(9, 4.2))
cats = ["Net value created\n(before farmer payments)", "Paid to farmers", "Left for project"]
s0 = next(s for s in sc if s["id"] == "S0")
s3 = next(s for s in sc if s["id"] == REC)
v0 = [s0["Total net value (NPV)"], s0["Farmer payments (NPV)"], s0["NPV, carbon-funded"]]
v3 = [s3["Total net value (NPV)"], s3["Farmer payments (NPV)"], s3["NPV, carbon-funded"]]
x = range(len(cats))
w = 0.36
b0 = ax.bar([i - w / 2 for i in x], v0, w, color=GREY, label="S0 Original design", edgecolor="white", linewidth=2)
b3 = ax.bar([i + w / 2 for i in x], v3, w, color=BLUE, label=f"{REC} Recommended", edgecolor="white", linewidth=2)
for bs, vs in ((b0, v0), (b3, v3)):
    for b, v in zip(bs, vs):
        ax.text(b.get_x() + b.get_width() / 2, v + (120_000 if v >= 0 else -120_000), musd(v),
                ha="center", va="bottom" if v >= 0 else "top", fontsize=9, color=INK)
ax.axhline(0, color=INK2, linewidth=1)
ax.set_xticks(list(x))
ax.set_xticklabels(cats)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: musd(v) if v else "0"))
ax.set_ylabel("NPV at 10% (USD)")
ax.grid(axis="x", visible=False)
ax.legend(frameon=False, loc="upper right")
title(ax, "The original design paid farmers more than the project created",
      "NPV of value created and its split: original design vs recommended scenario")
footer(fig)
fig.savefig(OUT / "02_value_split.png")
plt.close(fig)

# 3. Annual VCUs by methodology, recommended scenario ------------------------
fig, ax = plt.subplots(figsize=(9, 4.4))
yrs = list(range(1, 21))
bottom = [0.0] * 20
for name in ("Biochar", "Neem trees", "Soil carbon"):
    ser = s3["vcu_series"][name]
    if sum(ser) == 0:
        continue
    ax.bar(yrs, ser, bottom=bottom, color=METHOD_COLOR[name], width=0.72, label=name,
           edgecolor="white", linewidth=1.5)
    bottom = [a + b for a, b in zip(bottom, ser)]
tot = sum(bottom)
ax.set_xticks(yrs)
ax.set_xlabel("Project year")
ax.set_ylabel("VCUs issued (t CO2e)")
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.grid(axis="x", visible=False)
ax.legend(frameon=False, loc="upper left", ncol=2)
ax.annotate("Neem credits issue at\n5-yearly verifications", xy=(10, bottom[9]), xytext=(12.2, bottom[9] * 1.02),
            fontsize=8.5, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
title(ax, f"Biochar supplies a steady base; {tot:,.0f} VCUs over 20 years",
      f"Credits issued per year, {REC}: {s3['Farmers in project area']:,.0f} Burley farmers, biochar + neem")
footer(fig)
fig.savefig(OUT / "03_vcus_by_year.png")
plt.close(fig)

# 4. Cumulative cash, all scenarios -------------------------------------------
fig, ax = plt.subplots(figsize=(9, 4.6))
for s in sc:
    rec = s["id"] == REC
    col = BLUE if rec else (ORANGE if s["id"] == "S4" else GREY)
    ax.plot(yrs, s["cum"], color=col, linewidth=2.4 if rec else 1.6, marker="o" if rec else None, ms=3.5)
    ax.text(20.3, s["cum"][-1], f"{s['id']} {musd(s['cum'][-1])}", va="center", fontsize=8.5,
            color=INK if rec else INK2, fontweight="bold" if rec else "normal")
ax.axhline(0, color=INK2, linewidth=1)
ax.set_xlim(1, 22.5)
ax.set_xticks(yrs)
ax.set_xlabel("Project year")
ax.set_ylabel("Cumulative net cash to project (USD)")
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: musd(v) if v else "0"))
ax.grid(axis="x", visible=False)
be = s3["Break-even year (cumulative cash >= 0)"]
title(ax, f"{REC} pays back in year {be}; designs limited to the Vinukonda area barely break even or lose money",
      "Cumulative project cash flow, undiscounted, by scenario (S4 in orange keeps the soil leg)")
footer(fig)
fig.savefig(OUT / "04_cumulative_cash.png")
plt.close(fig)

# 5. Tornado, recommended scenario --------------------------------------------
sens = json.load(open(ROOT / "outputs" / f"sensitivity_S3_Scale_to_Burley_belt.json"))
base = sens[-1]["base_npv"]
rows = [r for r in sens[:-1] if abs(r["npv_high"] - r["npv_low"]) > 1]
rows.sort(key=lambda r: abs(r["npv_high"] - r["npv_low"]))
fig, ax = plt.subplots(figsize=(9, 4.8))
for i, r in enumerate(rows):
    lo, hi = sorted((r["npv_low"], r["npv_high"]))
    ax.barh(i, hi - lo, left=lo, color=BLUE, height=0.6, edgecolor="white")
    ax.text(lo - 30_000, i, musd(lo), va="center", ha="right", fontsize=8.5, color=INK2)
    ax.text(hi + 30_000, i, musd(hi), va="center", ha="left", fontsize=8.5, color=INK2)
ax.axvline(base, color=INK, linewidth=1.2)
ax.text(base + 30_000, len(rows) - 0.3, f"Base {musd(base)}", ha="left", va="bottom", fontsize=9, color=INK)
ax.set_ylim(-0.6, len(rows) + 0.4)
ax.axvline(0, color=RED, linewidth=1, linestyle="--")
ax.text(20_000, len(rows) - 0.3, "Break-even\n(NPV = 0)", color=RED, fontsize=8.5, ha="left", va="bottom")
names = {"stalk_dm_t_ha": "Dry stalk yield (1.5-4 t/ha)", "price_biochar": "Biochar price ($100-160/t)",
         "artisanal_discount": "Artisanal-kiln price discount (10-40%)",
         "biochar_c_content": "Biochar carbon content (45-70%)",
         "stalk_handling_inr_t": "Stalk handling cost (Rs 800-2,000/t)",
         "adopt_y3": "Farmer enrolment (60-95%)", "discount_rate": "Discount rate (8-14%)",
         "price_tree": "Tree credit price ($10-25/t)", "neem_survival": "Neem survival (50-85%)"}
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([names.get(r["key"], r["name"]) for r in rows])
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: musd(v) if v else "0"))
ax.set_xlabel("Project NPV at 10% (USD)")
ax.grid(axis="y", visible=False)
ax.set_xlim(min(0, min(r["npv_low"] for r in rows)) - 600_000, max(max(r["npv_high"], r["npv_low"]) for r in rows) + 600_000)
title(ax, "NPV stays positive across every input range tested",
      f"{REC} project NPV with each driver at its low and high value, others at base")
footer(fig, "Ranges from the model's inputs register.")
fig.savefig(OUT / "05_tornado_S3.png")
plt.close(fig)
print("charts:", sorted(p.name for p in OUT.glob("*.png")))
