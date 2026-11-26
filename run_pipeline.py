"""Run the environmental model and write per-unit curves for the Excel model.

Outputs (outputs/):
  env_curves.csv  - by year since adoption / tree age (1..20):
                    soil removal per ha (P10/P50/P90), neem stock and increment per tree
  env_summary.csv - scalar factors: biochar t CO2 per t stalk, stalk per ha,
                    biochar application rate, trees per farm, climate check
  soil_runs.csv   - every Monte Carlo soil run (for plots and audits)
"""
from pathlib import Path
import csv

import numpy as np

from src.params import load_params, load_register
from src import biochar, neem_trees, soil_carbon
from src.climate import climate_table

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
YEARS = 20


def included_zones():
    with open(ROOT / "data" / "zones.csv", newline="", encoding="utf-8") as f:
        return [z for z in csv.DictReader(f) if z["include"] == "1"]


def main():
    OUT.mkdir(exist_ok=True)
    p, reg = load_params(), load_register()

    soil_base, soil_detail = soil_carbon.removal_curve(p, YEARS, return_detail=True)
    sg = dict(p, soil_oc_pct=1.56)                       # SoilGrids SOC test case
    soil_sg = soil_carbon.removal_curve(sg, YEARS)
    mc = soil_carbon.monte_carlo(p, reg, n=150, years=YEARS)
    neem_stock = neem_trees.stock_curve(p, YEARS)
    neem_inc = neem_trees.increment_curve(p, YEARS)

    with open(OUT / "env_curves.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "soil_tco2_ha_base", "soil_tco2_ha_p10", "soil_tco2_ha_p50",
                    "soil_tco2_ha_p90", "neem_stock_tco2_tree", "neem_inc_tco2_tree"])
        for i in range(YEARS):
            w.writerow([i + 1, round(soil_base[i], 5), round(mc["p10"][i], 5),
                        round(mc["p50"][i], 5), round(mc["p90"][i], 5),
                        round(neem_stock[i], 6), round(neem_inc[i], 6)])

    np.savetxt(OUT / "soil_runs.csv", mc["runs"], delimiter=",", fmt="%.5f")

    zones = included_zones()
    farmers = sum(float(z["farmers"]) for z in zones)
    area_ha = sum(float(z["area_acres"]) for z in zones) / p["acres_per_ha"]
    farm_ha = p["avg_farm_ha"]
    summary = {
        "zones_included": "+".join(z["zone"] for z in zones),
        "farmers": farmers,
        "area_ha": round(area_ha, 1),
        "avg_farm_ha": round(farm_ha, 3),
        "biochar_tco2_per_t_stalk": round(biochar.tco2_per_t_stalk(p), 5),
        "stalk_t_per_ha_collected": round(biochar.stalk_t_per_ha(p), 4),
        "biochar_rate_t_ha": round(biochar.biochar_rate_t_ha(p), 4),
        "trees_per_farm": round(neem_trees.trees_per_farm(farm_ha, p), 2),
        "soil_20yr_cum_tco2_ha_base": round(float(soil_base.sum()), 3),
        "soil_20yr_cum_tco2_ha_soilgrids_soc": round(float(soil_sg.sum()), 3),
        "soil_initial_soc_tc_ha": round(soil_detail["soc0"], 2),
        "soil_iom_share": round(soil_detail["iom_share"], 3),
        "climate_source": "Earth Engine CHIRPS/ERA5-Land 2015-2024",
        "neem_stock_age20_tco2_tree": round(float(neem_stock[-1]), 4),
        "annual_rain_mm": round(sum(m["rain_mm"] for m in climate_table()), 1),
        "annual_pet_mm": round(sum(m["pet_mm"] for m in climate_table()), 1),
    }
    with open(OUT / "env_summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value"])
        for k, v in summary.items():
            w.writerow([k, v])
    for k, v in summary.items():
        print(f"{k:32s} {v}")


if __name__ == "__main__":
    main()
