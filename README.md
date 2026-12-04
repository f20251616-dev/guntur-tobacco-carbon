# Guntur Tobacco Carbon Project

Can tobacco farmers in Andhra Pradesh earn carbon credits from crop waste they now burn?

This project answers that for Burley tobacco farmers around Vinukonda, in the Guntur tobacco belt. It maps the tobacco fields from satellite images, estimates how much carbon the farms could lock away, and tests whether a carbon project would pay for itself.

**Short answer:** yes, if it is run at the scale of the whole Burley belt (about 20,000 farmers). At the scale of one area (about 1,800 farmers) it loses money.

![Tobacco fields mapped from satellite](outputs/tobacco_map.png)

## Key results

For the recommended design (scenario S3):

| | |
|---|---|
| Tobacco mapped from satellite | about 6,400 acres around Vinukonda |
| Farmers covered | 19,976 across Bapatla, Guntur, Palnadu and Prakasam |
| Carbon locked away over 20 years | 706,551 tonnes of CO2 |
| Total cost vs carbon income | $22.1M vs $47.4M |
| Project value today (NPV at 10%) | +$2.19M |
| Extra income per farmer | about Rs 5,746 a year |

These are model estimates, not issued carbon credits. See [Limitations](#limitations).

## Where to start

| If you want to... | Open |
|---|---|
| See the project with maps and charts | [`docs/index.html`](docs/index.html) (download and open in a browser) |
| Read the financial model | [`model/Guntur_Tobacco_Carbon_Project_Model.xlsx`](model/Guntur_Tobacco_Carbon_Project_Model.xlsx) |
| Compare the five designs | [`model/scenarios/`](model/scenarios/) (one Excel file each) |
| Check any number's source | [`data/inputs_register.csv`](data/inputs_register.csv) |

## How it works

### 1. Find the tobacco fields

Satellite images (Sentinel-2) from June 2024 to May 2025 show how green each 20 m patch of farmland is every month.

| Step 1: all winter crops | Step 2: grouped by growth pattern | Step 3: tobacco only |
|---|---|---|
| ![Winter crop pixels](docs/img/shots/pipe_cropland.jpg) | ![Eight crop groups](docs/img/shots/pipe_groups.jpg) | ![Tobacco fields](docs/img/shots/pipe_tobacco.jpg) |

- Fields are sorted into 8 groups by how they green up and dry out over the winter season.
- One group matches tobacco: green from November, peaking in December and January, harvested by March.
- That group also includes Bengal gram, so only fields still green in February are counted as tobacco. Tobacco stays in the field longer.
- Result: about 6,400 acres of tobacco.

### 2. Estimate the carbon

The project has three possible ways to earn credits, each following a Verra method (Verra is the largest carbon credit registry):

| Activity | Verra method | What it does |
|---|---|---|
| **Biochar** | VM0044 | Tobacco stalks, now burnt or left in the field, are turned into charcoal (biochar) in village kilns and mixed back into the soil, where the carbon stays for centuries. |
| **Neem trees** | VM0047 | About 54 neem trees per farmer are planted along field edges and store carbon as they grow. |
| **Green manure** | VM0042 | A cover crop is grown before tobacco to add carbon to the soil. Dropped from the recommended design because it costs more than it earns. |

Key figures from the models:

- Biochar: 0.44 tonnes of CO2 locked away per tonne of dry stalk.
- Neem: 0.44 tonnes of CO2 per tree by age 20.
- Soil: about 21 tonnes of CO2 per hectare over 20 years.

### 3. Test the money

The Excel model runs 20 years of costs and carbon income. It was tested on five designs:

| Scenario | Design | Farmers | Project value (NPV) | Farmer income (Rs/yr) |
|---|---|---|---|---|
| S0 | Original: all three activities, Vinukonda only | 1,833 | -$0.73M | 6,084 |
| S1 | Drop green manure | 1,833 | -$0.39M | 5,386 |
| S2 | Also pay farmers from profit, not revenue | 1,833 | -$0.03M | 3,063 |
| **S3** | **Also scale to the whole Burley belt** | **19,976** | **+$2.19M** | **5,746** |
| S4 | Whole belt, all three activities | 19,976 | +$1.17M | 4,286 |

**Why S3 wins:** fixed costs such as registration and audits are spread over ten times more farmers. It stays profitable even when each key input is set to its worst tested value. The lowest result is +$0.85M, at a biochar price of $100 per tonne.

**Why the original failed:** it created only about $22k of value but paid farmers 50% of all revenue (about $0.76M).

S3 also ranks first when the designs are scored on company value (weight 1.5), farmer income (1.3) and environment (1.15).

## Limitations

- **Tobacco map not checked on the ground.** Checking 20 to 50 fields with GPS would give an accuracy figure.
- **Stalk yield and biochar carbon are assumed.** They need to be measured by weighing stalks and lab-testing the biochar. Stalk yield affects profit more than anything else.
- **Belt figures are extended from Vinukonda.** The coastal districts have lighter soils.
- **Costs are placeholders** until real quotes from kiln suppliers and auditors.
- **Burning is only partly proven.** Satellite fire data shows fire on 7.4% of tobacco area, which is a lower bound because small fires are often missed.
- **Green manure may already be used** on some farms. Those farms could not earn credits for it.

<details>
<summary><b>Technical details</b> (soil model, data sources, methods)</summary>

**Satellite mapping (Google Earth Engine).** Sentinel-2 surface reflectance with cloud masking, monthly median NDVI, NDRE and NBR. Cropland mask from Dynamic World. k-means clustering (8 groups) on October to March NDVI and NDRE. Tobacco rule: group 1 AND February NDVI of 0.65 or more. Seven fields were digitised by hand: mean 0.77 ha, perimeter 1.20 times that of a square of the same area.

**Climate and soil.** Rainfall from CHIRPS and temperature from ERA5-Land, 2015 to 2024: 905 mm a year, peaking in September. Clay 33% and bulk density 1.45 from SoilGrids under the tobacco mask. Fire from NASA FIRMS. Burn index (dNBR) from January to April 2025.

**Soil carbon model (RothC-26.3).**
- Full running topsoil moisture deficit.
- Inert-pool calibration: active pools are run to equilibrium at realistic baseline inputs (0.8 t C/ha/yr), and the rest of measured soil carbon is treated as inert (86%). This gives a flat baseline, so credits come only from the change in practice.
- Soil is sampled each August, before green manure is ploughed in.
- 150 Monte Carlo runs give P10, P50 and P90 ranges.

**Biochar factor.** 0.30 biochar yield × 0.55 carbon content × 0.80 permanence × 44/12 × 0.9 (after project emissions) = 0.4356 t CO2 per t dry stalk. Biochar is applied at 0.53 t/ha, below the about 0.9 t/ha at which a field study saw tobacco growth suffer.

**Neem growth.** Chapman-Richards curve (maximum 450 kg biomass, k 0.08, p 2.5, carbon fraction 0.47). Trees per farm come from field size and edge length at 5 m spacing and 70% survival.

**Excel model.** Sheets: Summary, Assumptions, Env_Curves, Activity, Credits, CashFlow, Sensitivity, Checks, Scenario_Scoring. Blue cells are inputs; every other number is a formula. Ten automatic checks all pass.

</details>

## Repository layout

```
data/          all inputs, with sources (inputs_register.csv) and Earth Engine exports (raw/)
gee/           Earth Engine scripts
src/           model code: soil, neem, biochar, climate
tests/         automated checks on the models
outputs/       model results and charts
model/         Excel workbooks (final model, base template, one per scenario)
docs/          project website
```

<details>
<summary><b>Rebuild everything from scratch</b></summary>

```bash
pip install -r requirements.txt
R=path/to/recalc.py   # LibreOffice helper that recalculates Excel formulas
python run_pipeline.py                                         # carbon models
python build_excel.py && python $R model/Guntur_Tobacco_Carbon_Model.xlsx 120
python scenarios.py $R && python make_scenario_files.py $R     # five scenarios
python sensitivity.py $R model/scenarios/S3_Scale_to_Burley_belt.xlsx
python make_best_file.py && python $R model/Guntur_Tobacco_Carbon_Project_Model.xlsx 120
python make_charts.py
python make_site.py                                            # website
pytest
```

The 60 MB monthly greenness file is not stored here. Export `guntur_rabi_ndvi_stack` from `gee/guntur_tobacco_phase2_prototype.js` into `data/raw/` to rebuild the tobacco and greenness maps. Everything else runs from the files in this repo.

</details>

---

Built by Krishna Gupta, B.E. Environmental & Sustainability Engineering, BITS Pilani. Extends my [UP rice soil-carbon project](https://github.com/f20251616-dev/up-rice-carbon-project).
