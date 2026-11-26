"""Tests for the Guntur tobacco carbon model."""
import csv
from pathlib import Path

import numpy as np
import pytest

from src.params import load_params, load_register
from src.climate import climate_table
from src import rothc_model as r, soil_carbon, neem_trees, biochar

ROOT = Path(__file__).resolve().parents[1]
P = load_params()


# ---------- inputs register ----------
def test_register_has_no_blank_values_or_duplicate_keys():
    reg = load_register()
    keys = [x["key"] for x in reg]
    assert len(keys) == len(set(keys))
    assert all(x["value"] is not None for x in reg)
    assert all(x["status"] and x["source"] for x in reg)


def test_register_ranges_bracket_base_value():
    for x in load_register():
        if x["low"] is not None and x["high"] is not None:
            assert x["low"] <= x["value"] <= x["high"], x["key"]


# ---------- climate ----------
def test_climate_has_twelve_plausible_months():
    c = climate_table()
    assert len(c) == 12
    assert 700 < sum(m["rain_mm"] for m in c) < 1200
    assert all(15 < m["temp_c"] < 40 for m in c)


# ---------- RothC ----------
def test_temperature_factor_increases_with_heat():
    assert r.temp_factor(35) > r.temp_factor(25) > r.temp_factor(10) > 0
    assert r.temp_factor(-10) == 0


def test_moisture_factor_bounded():
    md = r.max_tsmd(33, 30)
    for acc in np.linspace(md, 0, 20):
        assert 0.2 <= r.moisture_factor(acc, md) <= 1.0


def test_baseline_is_flat_and_iom_is_positive():
    _, d = soil_carbon.removal_curve(P, 20, return_detail=True)
    assert 0 < d["iom_share"] < 1
    assert np.allclose(d["base"], d["base"][0], atol=0.01)   # equilibrium baseline


def test_green_manure_adds_soil_carbon_with_diminishing_returns():
    a = soil_carbon.removal_curve(P, 20)
    assert (a > 0).all()
    assert a[19] < a[2]            # saturation: later years gain less
    assert 10 < a.sum() < 40       # 20-year total, t CO2/ha (sanity band)


def test_no_green_manure_means_no_credits():
    a = soil_carbon.removal_curve(dict(P, gm_biomass_t=0.0), 20)
    assert np.allclose(a, 0, atol=1e-9)


def test_credits_independent_of_initial_soc_under_iom_calibration():
    low = soil_carbon.removal_curve(dict(P, soil_oc_pct=0.5), 10).sum()
    high = soil_carbon.removal_curve(dict(P, soil_oc_pct=1.56), 10).sum()
    assert low == pytest.approx(high, rel=1e-6)


# ---------- neem ----------
def test_neem_stock_grows_and_saturates():
    s = neem_trees.stock_curve(P, 40)
    assert (np.diff(s) > 0).all()
    assert s[-1] < P["neem_bmax_kg"] / 1000 * P["tree_c_fraction"] * 44 / 12


def test_trees_per_farm_scales_with_area():
    assert neem_trees.trees_per_farm(2.0, P) > neem_trees.trees_per_farm(1.0, P) > 0


# ---------- biochar ----------
def test_biochar_factor_hand_calculation():
    expected = 0.30 * 0.55 * 0.80 * 44 / 12 * (1 - 0.10) * (1 - 0.0)
    assert biochar.tco2_per_t_stalk(P) == pytest.approx(expected, rel=1e-9)


def test_biochar_application_rate_below_inhibition_threshold():
    assert biochar.biochar_rate_t_ha(P) <= 0.9


# ---------- pipeline outputs ----------
def test_env_curves_output_shape():
    rows = list(csv.DictReader(open(ROOT / "outputs" / "env_curves.csv")))
    assert len(rows) == 20
    assert [int(x["year"]) for x in rows] == list(range(1, 21))
    for x in rows:
        assert float(x["soil_tco2_ha_p10"]) <= float(x["soil_tco2_ha_p50"]) <= float(x["soil_tco2_ha_p90"])
