"""Monthly climate for the Vinukonda tobacco area.

Primary source: data/raw/guntur_climate_normals.csv, exported from Earth Engine
(gee/addon_climate_soil_fire.js): 2015-2024 monthly means over the 30 x 30 km
study box -- CHIRPS rainfall, ERA5-Land air temperature and ERA5-Land
potential evaporation (used as RothC's open-pan evaporation).

Fallback (if that file is missing): IMD 1991-2020 normals for Ongole, with
assumed minimum temperatures and Thornthwaite PET.
"""
from pathlib import Path
import csv

import numpy as np

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
GEE_CSV = Path(__file__).resolve().parents[1] / "data" / "raw" / "guntur_climate_normals.csv"

# Fallback: Ongole IMD normals
RAIN_MM = np.array([13.1, 5.2, 9.2, 17.7, 58.7, 61.6, 84.2, 121.0, 145.8, 225.9, 156.2, 24.9])
TMAX_C = np.array([30.9, 32.5, 34.7, 36.4, 39.8, 38.0, 35.7, 35.0, 34.8, 33.3, 31.5, 30.8])
TMIN_C = np.array([20.0, 21.0, 23.0, 26.0, 28.0, 28.0, 27.0, 26.0, 26.0, 24.0, 22.0, 20.0])


def thornthwaite_pet(tmean_c: np.ndarray) -> np.ndarray:
    """Monthly PET (mm) by Thornthwaite (1948); high-temperature branch above 26.5 C."""
    t = np.clip(tmean_c, 0, None)
    heat_index = np.sum((t / 5.0) ** 1.514)
    a = 6.75e-7 * heat_index**3 - 7.71e-5 * heat_index**2 + 1.792e-2 * heat_index + 0.49239
    return np.where(t > 26.5, -415.85 + 32.24 * t - 0.43 * t**2,
                    16.0 * (10.0 * t / heat_index) ** a)


def climate_table(source: str = "auto"):
    """12 dicts with month, temp_c, rain_mm, pet_mm. source: 'auto' | 'gee' | 'ongole'."""
    if source in ("auto", "gee") and GEE_CSV.exists():
        rows = sorted(csv.DictReader(open(GEE_CSV, encoding="utf-8")),
                      key=lambda r: float(r["month"]))
        return [{"month": MONTHS[i], "temp_c": float(r["temp_mean_c"]),
                 "rain_mm": float(r["rain_mm"]), "pet_mm": float(r["pet_mm"])}
                for i, r in enumerate(rows)]
    if source == "gee":
        raise FileNotFoundError(GEE_CSV)
    tmean = (TMAX_C + TMIN_C) / 2.0
    pet = thornthwaite_pet(tmean)
    return [{"month": m, "temp_c": float(t), "rain_mm": float(r), "pet_mm": float(p)}
            for m, t, r, p in zip(MONTHS, tmean, RAIN_MM, pet)]
