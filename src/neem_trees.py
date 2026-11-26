"""VM0047 leg: neem (Azadirachta indica) planted along tobacco field edges.

Growth: Chapman-Richards curve for total (above + below ground) dry biomass
per tree. Parameters in the inputs register are placeholders, sanity-checked
against the 122.3 kg/tree mean reported for dryland neem at CRIDA Hyderabad
(Noor Mohamed et al. 2018). Recalibrate with a DBH/height survey and the
CRIDA allometric equations once trees are measured.

Tree count: census approach (VM0047) - every tree on the field edge is a
planting unit, counted and tagged.
"""
import math

import numpy as np

CO2_PER_C = 44.0 / 12.0


def biomass_kg(age: float, bmax: float, k: float, p: float) -> float:
    """Total dry biomass (kg) of one neem tree at a given age (years)."""
    if age <= 0:
        return 0.0
    return bmax * (1.0 - math.exp(-k * age)) ** p


def stock_tco2_per_tree(age: float, prm: dict) -> float:
    """Carbon stock of one tree in t CO2."""
    b = biomass_kg(age, prm["neem_bmax_kg"], prm["neem_k"], prm["neem_p"])
    return b / 1000.0 * prm["tree_c_fraction"] * CO2_PER_C


def stock_curve(prm: dict, years: int = 20) -> np.ndarray:
    """Stock per tree (t CO2) at ages 1..N."""
    return np.array([stock_tco2_per_tree(a, prm) for a in range(1, years + 1)])


def increment_curve(prm: dict, years: int = 20) -> np.ndarray:
    """Annual removal per tree (t CO2/yr) at ages 1..N."""
    s = stock_curve(prm, years)
    return np.diff(np.concatenate([[0.0], s]))


def field_perimeter_m(field_ha: float, prm: dict) -> float:
    """Perimeter of one field: a square of the same area x the shape factor
    measured from digitised fields (real fields are longer than squares)."""
    return 4.0 * math.sqrt(field_ha * 10_000.0) * prm["field_shape_factor"]


def trees_per_farm(farm_ha: float, prm: dict) -> float:
    """Surviving neem trees on one farmer's holding.

    A holding is split into fields of avg_field_ha (from digitised fields);
    each field edge is planted where available (shared bunds counted once).
    """
    n_fields = farm_ha / prm["avg_field_ha"]
    perimeter = n_fields * field_perimeter_m(prm["avg_field_ha"], prm)
    plantable = perimeter * prm["boundary_plantable_share"]
    return plantable / prm["neem_spacing_m"] * prm["neem_survival"]
