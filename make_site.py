"""Rebuild the project website in docs/ from the model outputs.

Renders the Earth Engine rasters in data/raw/ as web map layers (docs/img/)
and refreshes the data embedded in docs/index.html (the `const D=...;` line)
from outputs/. Run after run_pipeline.py, scenarios.py and sensitivity.py.

    python make_site.py

Needs data/raw/guntur_rabi_ndvi_stack.tif (60 MB, not in git; export it with
gee/guntur_tobacco_phase2_prototype.js). Without it the monthly NDVI layers
are skipped and the existing images are kept.
"""
import csv
import json
import os
import re

import numpy as np
import rasterio
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "outputs")
SITE = os.path.join(ROOT, "docs")
IMG = os.path.join(SITE, "img")
WIDTH = 900
MONTHS = ["oct", "nov", "dec", "jan", "feb", "mar"]


def hexc(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def ramp(values, stops):
    st = np.array([[v, *hexc(c)] for v, c in stops])
    rgb = np.zeros(values.shape + (3,))
    for k in range(3):
        rgb[..., k] = np.interp(values, st[:, 0], st[:, k + 1])
    return rgb


def save(rgb, name, size, jpeg_quality=None):
    im = Image.fromarray(rgb.astype("uint8"))
    if jpeg_quality:
        im.resize(size, Image.BILINEAR).save(os.path.join(IMG, name + ".jpg"), quality=jpeg_quality, optimize=True)
    else:
        im.resize(size, Image.NEAREST).quantize(colors=32).save(os.path.join(IMG, name + ".png"), optimize=True)


def render_layers():
    os.makedirs(IMG, exist_ok=True)
    clusters = rasterio.open(os.path.join(RAW, "guntur_phenology_clusters.tif")).read(1)
    dnbr = rasterio.open(os.path.join(RAW, "guntur_dnbr_2025.tif")).read(1)
    crop = ~np.isnan(dnbr)
    h, w = clusters.shape
    size = (WIDTH, int(WIDTH * h / w))
    non, other = hexc("#1b1f1a"), hexc("#5b5f55")

    stack_path = os.path.join(RAW, "guntur_rabi_ndvi_stack.tif")
    ndvi = rasterio.open(stack_path).read() if os.path.exists(stack_path) else None

    # Tobacco (Option B): cluster 1 and February NDVI >= 0.65
    if ndvi is not None:
        tob = crop & (clusters == 1) & (ndvi[4] >= 0.65)
        rgb = np.zeros((h, w, 3)); rgb[:] = non; rgb[crop] = other; rgb[tob] = hexc("#9fe05a")
        save(rgb, "tobacco", size)

    pal = ["#7d8a6a", "#9fe05a", "#8a7458", "#6d6a8c", "#3f7a5a", "#b9a36a", "#5b8fa8", "#a8724f"]
    rgb = np.zeros((h, w, 3)); rgb[:] = non
    for c, col in enumerate(pal):
        rgb[crop & (clusters == c)] = hexc(col)
    save(rgb, "clusters", size)

    if ndvi is not None:
        stops = [(0.05, "#3a2a1c"), (0.25, "#7a5a36"), (0.45, "#a9a24e"), (0.65, "#5f9a2e"), (0.85, "#1f5d1a")]
        for i, m in enumerate(MONTHS):
            rgb = ramp(np.nan_to_num(ndvi[i], nan=0.05), stops)
            rgb[np.isnan(ndvi[i])] = hexc("#2a2d2a")
            save(rgb, "ndvi_" + m, size, jpeg_quality=78)

    stops = [(-0.1, "#4a4e46"), (0.1, "#7d7466"), (0.27, "#c98a3c"), (0.5, "#d8542a"), (0.8, "#ffd0a0")]
    rgb = ramp(np.nan_to_num(dnbr, nan=-1), stops)
    rgb[~crop] = non
    save(rgb, "dnbr", size, jpeg_quality=78)


def pack_data():
    keep = ["Farmers in project area", "Total VCUs", "Biochar (VM0044)", "Soil carbon (VM0042)",
            "Neem trees (VM0047)", "Total investment", "Total payout (carbon revenue)",
            "Net gain (payout - investment)", "Return per $1 invested",
            "Payback year (before farmer payments)", "Peak cash needed before income catches up",
            "NPV, carbon-funded", "Total net value (NPV)", "Farmer payments (NPV)",
            "Average farmer income at full scale (INR/farmer/yr)"]
    scen = []
    for s in json.load(open(os.path.join(OUT, "scenarios.json"))):
        d = {k: (round(s[k], 2) if isinstance(s[k], float) else s[k]) for k in keep}
        d.update(id=s["id"], name=s["name"], why=s["why"],
                 vcu={k: [round(x) for x in v] for k, v in s["vcu_series"].items()},
                 cum=[round(x) for x in s["cum"]])
        scen.append(d)
    clusters = [dict(c=int(float(r["cluster"])), acres=round(float(r["acres"])),
                     ndvi=[round(float(r[f"{i}_NDVI"]), 3) for i in range(12)])
                for r in csv.DictReader(open(os.path.join(RAW, "guntur_cluster_stats.csv")))]
    climate = [dict(m=int(float(r["month"])), rain=round(float(r["rain_mm"]), 1),
                    t=round(float(r["temp_mean_c"]), 1), tmax=round(float(r["temp_max_c"]), 1))
               for r in csv.DictReader(open(os.path.join(RAW, "guntur_climate_normals.csv")))]
    sens = json.load(open(os.path.join(OUT, "sensitivity_S3_Scale_to_Burley_belt.json")))
    env = list(csv.DictReader(open(os.path.join(OUT, "env_curves.csv"))))
    summ = {r["metric"]: r["value"] for r in csv.DictReader(open(os.path.join(OUT, "env_summary.csv")))}
    return dict(scen=scen, clusters=clusters, climate=climate,
                sens=[x for x in sens[:-1] if abs(x["npv_high"] - x["npv_low"]) > 1],
                sensBase=sens[-1]["base_npv"],
                neem=[round(float(e["neem_stock_tco2_tree"]), 4) for e in env],
                soil=[round(float(e["soil_tco2_ha_p50"]), 3) for e in env], summ=summ)


def inject(data):
    path = os.path.join(SITE, "index.html")
    html = open(path, encoding="utf-8").read()
    blob = json.dumps(data, separators=(",", ":"))
    new, n = re.subn(r"const D=\{.*?\};\n", lambda _: "const D=" + blob + ";\n", html, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("could not find the `const D=...;` data line in docs/index.html")
    open(path, "w", encoding="utf-8").write(new)


if __name__ == "__main__":
    render_layers()
    inject(pack_data())
    print("docs/ rebuilt")
