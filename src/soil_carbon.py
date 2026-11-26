"""VM0042 soil-carbon leg: kharif green manure before rabi Burley tobacco.

Baseline: kharif fallow (Jun-Sep bare), tobacco Oct-Mar, roots and litter only
(stalks leave the field in both scenarios, so biochar carbon is never counted here).
Project: baseline + sunnhemp green manure grown Jun-Sep and incorporated in Sep.

Output: SOC removal per hectare by years since adoption (t CO2/ha/yr),
project minus baseline, as P10 / P50 / P90 from a Monte Carlo over uncertain inputs.
"""
import numpy as np

from .climate import climate_table
from .rothc_model import spin_up, run

CO2_PER_C = 44.0 / 12.0
TOBACCO_MONTHS = {0, 1, 2, 9, 10, 11}        # Jan-Mar, Oct-Dec vegetated
GM_MONTHS = {5, 6, 7, 8}                     # Jun-Sep cover crop
ROOT_INPUT_MONTHS = [0, 1, 2]                # tobacco roots/litter enter Jan-Mar
GM_INPUT_MONTH = 8                           # incorporated in Sep


def soc_stock(oc_pct: float, bd: float, depth_cm: float) -> float:
    """Initial SOC stock (t C/ha) = OC% x bulk density x depth."""
    return oc_pct * bd * depth_cm


def schedules(base_c_input: float, gm_c: float):
    """Monthly cover flags and C inputs for baseline and project."""
    base_cover = [m in TOBACCO_MONTHS for m in range(12)]
    has_gm = gm_c > 0
    proj_cover = [m in TOBACCO_MONTHS or (has_gm and m in GM_MONTHS) for m in range(12)]
    base_in = [0.0] * 12
    for m in ROOT_INPUT_MONTHS:
        base_in[m] = base_c_input / len(ROOT_INPUT_MONTHS)
    proj_in = list(base_in)
    proj_in[GM_INPUT_MONTH] += gm_c
    return base_cover, base_in, proj_cover, proj_in


def removal_curve(p: dict, years: int = 20, climate=None, return_detail=False):
    """Annual SOC removal (t CO2/ha/yr), project minus baseline, years 1..N.

    Baseline = equilibrium under pre-project practice (flat SOC); project adds
    kharif green manure. Soil is sampled each August, before incorporation.
    """
    climate = climate or climate_table()
    soc0 = soc_stock(p["soil_oc_pct"], p["soil_bd"], p["soil_depth_cm"])
    gm_c = p["gm_biomass_t"] * p["gm_c_fraction"]
    bc, bi, pc, pi = schedules(p["base_c_input"], gm_c)
    pools, acc, iom_share = spin_up(soc0, climate, bc, bi, p["soil_clay_pct"], p["soil_depth_cm"])
    base = run(pools, acc, years, climate, bc, bi, p["soil_clay_pct"], p["soil_depth_cm"])
    proj = run(pools, acc, years, climate, pc, pi, p["soil_clay_pct"], p["soil_depth_cm"])
    annual = np.diff(np.concatenate([[0.0], proj - base])) * CO2_PER_C
    if return_detail:
        return annual, {"soc0": soc0, "iom_share": iom_share, "base": base, "proj": proj}
    return annual


def monte_carlo(p: dict, register: list[dict], n: int = 150, years: int = 20, seed: int = 7):
    """Sample uncertain soil inputs uniformly within their register low/high.

    Returns dict of P10/P50/P90 arrays (t CO2/ha/yr) and the raw sample matrix.
    """
    rng = np.random.default_rng(seed)
    keys = ["soil_clay_pct", "soil_oc_pct", "soil_bd", "base_c_input", "gm_biomass_t"]
    bounds = {r["key"]: (r["low"], r["high"]) for r in register if r["key"] in keys}
    runs = []
    for _ in range(n):
        q = dict(p)
        for k in keys:
            lo, hi = bounds[k]
            q[k] = rng.uniform(lo, hi)
        runs.append(removal_curve(q, years))
    runs = np.array(runs)
    return {
        "p10": np.percentile(runs, 10, axis=0),
        "p50": np.percentile(runs, 50, axis=0),
        "p90": np.percentile(runs, 90, axis=0),
        "runs": runs,
    }
