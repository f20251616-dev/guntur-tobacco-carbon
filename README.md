# Guntur Tobacco Carbon Project

An environmental and financial model of a Verra carbon project for Burley tobacco
farmers around Vinukonda, Andhra Pradesh (Palnadu/Prakasam border, the Guntur
tobacco belt). Tobacco stalks become biochar (VM0044) and neem trees go on field
edges (VM0047). Built as a portfolio project and a discussion basis for a CSR
programme with a tobacco leaf buyer (GPIL).

It extends my [UP rice soil-carbon MRV pipeline](https://github.com/f20251616-dev/up-rice-carbon-project):
satellite field mapping in Google Earth Engine, a RothC soil-carbon model with
Monte Carlo uncertainty, and an Excel financial model in which every formula
traces back to a sourced or flagged input.

## At a glance (recommended design, S3)

| | |
|---|---|
| Tobacco mapped from Sentinel-2 | ~6,400 acres in a 30 x 30 km box around Vinukonda |
| Farmers at full scale | 19,976 across Bapatla, Guntur, Palnadu and Prakasam |
| Credits over 20 years | 706,551 t CO2e (biochar 429,344; neem 277,207) |
| Investment vs carbon payout | $22.1M vs $47.4M (net gain $25.3M) |
| Project NPV at 10% | +$2.19M; stays positive across every tested input range |
| Farmer income | ~Rs 5,746 per farmer per year |

Model estimates, not issued credits. See [Limitations](#limitations-stated-up-front).

## Where to start

| You want | Open |
|---|---|
| The story, maps and interactive charts | [`docs/index.html`](docs/index.html) (project website) |
| The final financial model | [`model/Guntur_Tobacco_Carbon_Project_Model.xlsx`](model/Guntur_Tobacco_Carbon_Project_Model.xlsx) |
| One workbook per design scenario | [`model/scenarios/`](model/scenarios/) |
| Every input, with value, range and source | [`data/inputs_register.csv`](data/inputs_register.csv) |
| The Earth Engine scripts | [`gee/`](gee/) |

### From satellite to tobacco fields

| Wide net | Sorted by growth curve | Tobacco only |
|---|---|---|
| ![Rabi crop pixels](docs/img/shots/pipe_cropland.jpg) | ![Eight crop groups](docs/img/shots/pipe_groups.jpg) | ![Tobacco fields](docs/img/shots/pipe_tobacco.jpg) |
| Rabi-season crop pixels (red) | k-means groups by Oct-Mar greenness curve | Group 1 still green in February |

![Tobacco map](outputs/tobacco_map.png)

## Repository layout

```
data/
  inputs_register.csv      every model input: value, unit, low/high, status, source
  zones.csv                project areas (A = Vinukonda, live; B = Prakasam, to fill)
  raw/                     Earth Engine exports (rasters, cluster stats, climate, soil/fire, digitised fields)
gee/                       Earth Engine scripts (paste into code.earthengine.google.com)
src/                       model code: RothC soil, neem growth, biochar, climate, parameter loading
tests/                     pytest checks on the models (14 tests)
outputs/                   model results (curves, scenarios, sensitivity) and charts/
model/                     Excel workbooks: final model, base template, scenarios/
docs/                      project website (index.html + map layers and screenshots)

run_pipeline.py            environmental model  -> outputs/env_*.csv
build_excel.py             base Excel model     -> model/Guntur_Tobacco_Carbon_Model.xlsx
scenarios.py               runs S0-S4           -> outputs/scenarios.json
make_scenario_files.py     one workbook per scenario -> model/scenarios/
sensitivity.py             low/high sweep       -> Sensitivity sheet + outputs/sensitivity_*.json
make_best_file.py          final workbook with weighted scenario scoring
make_charts.py             PNG charts           -> outputs/charts/
make_site.py               website map layers and embedded data -> docs/
```

## Rebuild everything

```bash
pip install -r requirements.txt
R=path/to/recalc.py          # LibreOffice recalculation helper (any headless recalc works)
python run_pipeline.py
python build_excel.py && python $R model/Guntur_Tobacco_Carbon_Model.xlsx 120
python scenarios.py $R && python make_scenario_files.py $R
python sensitivity.py $R model/scenarios/S3_Scale_to_Burley_belt.xlsx
python make_best_file.py && python $R model/Guntur_Tobacco_Carbon_Project_Model.xlsx 120
python make_charts.py
python make_site.py
pytest tests -q
```

The 60 MB monthly NDVI stack is not in git; export `guntur_rabi_ndvi_stack` from
`gee/guntur_tobacco_phase2_prototype.js` into `data/raw/` to rebuild the
tobacco and NDVI map layers. Everything else runs from the committed data.

## What it models

| Methodology | Activity | Credit |
|---|---|---|
| **VM0044** Biochar | Tobacco stalks (burnt or left today) pyrolysed in village kilns, biochar returned to fields | Durable removal |
| **VM0042** Improved agricultural land management | Sunnhemp green manure in the kharif fallow before rabi tobacco | Soil-carbon removal, less N2O |
| **VM0047** ARR (census method) | Neem trees on field edges | Tree removal |

Curing barns and rice (VM0051) are out of scope: Burley is sun/air-cured, and
Verra has no usable route for barn-efficiency credits.

## Step 1: Finding the tobacco fields (Earth Engine)

1. Monthly cloud-masked Sentinel-2 composites, Jun 2024 to May 2025, over a
   30 x 30 km box around Vinukonda; cropland only (Dynamic World).
2. k-means (8 groups) on each pixel's Oct-Mar NDVI and NDRE growth curve.
3. **Group 1** rises in Nov, peaks Dec-Jan (NDVI 0.75) and falls by Mar: the
   rabi crop harvested Feb-Mar. Hand-clicked fields fell in this group.
4. Group 1 covers 23,050 acres, about 3x Palnadu's entire 2025 Burley area,
   so it mixes tobacco with Bengal gram. **Option B rule**: tobacco = group 1
   AND still green in February (NDVI >= 0.65), because tobacco stays in the
   field longer than gram. Result: **~6,400 acres**.
5. Seven tobacco fields were digitised: mean 0.77 ha, perimeter 1.20x a square.

## Step 2: Environmental model

**Soil (VM0042), RothC.** Climate from Earth Engine (905 mm rain, peak in
September). Clay 33% and bulk density 1.45 from SoilGrids under the tobacco
mask. Two changes from the UP version:

- *Full running moisture deficit*, replacing the single-month proxy.
- *Inert-pool calibration.* With realistic baseline inputs (0.8 t C/ha/yr),
  the hot climate cannot sustain the measured SOC through active pools alone.
  The model runs active pools to equilibrium and treats the remainder as inert
  organic matter (86% of SOC). The baseline is therefore flat, as VM0042
  assumes, and credits come only from the change in practice.
  Alternatives tested and rejected: a declining baseline (credits from avoided
  loss, which auditors challenge) and inflating baseline inputs to ~6 t C/ha/yr
  (unrealistic).
- Soil is sampled each August, before green-manure incorporation, so fresh
  residue is never credited.

Result: ~21 t CO2/ha over 20 years (P10-P90 from 150 Monte Carlo runs), front-loaded
and declining as the soil approaches its new equilibrium. Credits do not depend
on the starting SOC (0.5% CTRI vs 1.56% SoilGrids give the same result).

**Biochar (VM0044).** 0.436 t CO2 per t dry stalk; 0.53 t/ha biochar returned,
below the ~0.9 t/ha level where a field study saw tobacco growth inhibited.

**Neem (VM0047).** ~54 surviving trees per farmer; 0.44 t CO2 per tree by age 20.

## Step 3: Financial model (Excel)

Sheets: Summary, Assumptions, Env_Curves, Activity, Credits (cohort method),
CashFlow (incl. GPIL CSR-funded scenario), Sensitivity, Checks (10 automatic
tie-outs, all OK). Blue = input; change any value in Assumptions and every
sheet updates.

## Results: five design scenarios (one Excel file each, `model/scenarios/`)

| Scenario | Design | Farmers | Project NPV (10%) | Farmer income (Rs/yr) |
|---|---|---|---|---|
| S0 | Original: 3 legs, farmers paid 50% of gross, Vinukonda area | 1,833 | -$0.73M | 6,084 |
| S1 | Drop the soil leg | 1,833 | -$0.39M | 5,386 |
| S2 | + farmers paid 75% of net revenue | 1,833 | -$0.03M | 3,063 |
| **S3** | **+ scale to the four-district Burley belt** | **19,976** | **+$2.19M** | **5,746** |
| S4 | Belt with all three legs | 19,976 | +$1.17M | 4,286 |

Every lever is sourced or a stated design choice: the 75%-of-net farmer split
is the structure Indian smallholder programmes already offer; belt farmer and
area counts are 2025 district statistics. S3 stays positive with each driver at
its worst tested value (lowest: +$0.85M at a $100/t biochar price). Charts are
in `outputs/charts/`.

Why the original design failed: it created only ~$22k of value before farmers
were paid, then paid farmers 50% of gross revenue (~$0.76M). The soil leg buys
seed every year for few credits, and fixed costs need far more than ~1,800 farmers.

Caveat for S3: per-hectare factors (stalk yield, soil, field geometry) come from
the Vinukonda area and are applied to Bapatla, Guntur and Prakasam Burley, which
include lighter coastal soils. Validate with field data before using S3 externally.

## Limitations (stated up front)

- Tobacco area comes from a growth-pattern rule, **not checked on the ground**.
  20-50 GPS-verified fields would give an accuracy figure.
- Dry stalk yield (2.5 t/ha) and biochar carbon content are assumptions until
  stalks are weighed and biochar is lab-tested.
- RothC, not DNDC/DayCent; inert-pool share is calibrated, not measured
  (fractionation or radiocarbon tests would confirm it).
- Farmer count is derived (mapped area / Palnadu average holding).
- Costs are placeholders pending vendor and VVB quotes.
- Burn evidence: FIRMS detects fire on 7.4% of tobacco area (a lower bound;
  small stalk fires are often missed). Harvest also drops the burn index, so
  dNBR alone does not prove burning.
- Green manure may already be baseline practice on some farms (Tobacco Board
  supports it); those fields must be excluded for additionality.

Built by Krishna (BITS Pilani, Environmental & Sustainability Engineering).
