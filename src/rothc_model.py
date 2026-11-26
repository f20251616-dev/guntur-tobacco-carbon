"""RothC-26.3 monthly soil carbon model, adapted for Guntur black soils.

Changes from the UP rice version:
  * Full running topsoil moisture deficit (TSMD) carried month to month,
    replacing the single-month moisture proxy flagged as a limitation in UP.
  * Max TSMD scales with clay content and sampling depth (Coleman & Jenkinson).
  * Monthly vegetation cover and carbon inputs are passed as 12-month
    schedules, so kharif cover crops and rabi tobacco can be represented.
  * Pools start from an equilibrium spin-up under baseline management.

Pools: DPM, RPM, BIO, HUM, IOM (t C/ha).
"""
import numpy as np

K_DPM, K_RPM, K_BIO, K_HUM = 10.0, 0.3, 0.66, 0.02


def temp_factor(temp_c: float) -> float:
    """RothC temperature rate modifier (a)."""
    if temp_c < -5:
        return 0.0
    return 47.9 / (1.0 + np.exp(106.0 / (temp_c + 18.3)))


def max_tsmd(clay_pct: float, depth_cm: float) -> float:
    """Maximum topsoil moisture deficit (mm, negative) for vegetated soil."""
    return -(20.0 + 1.3 * clay_pct - 0.01 * clay_pct**2) * (depth_cm / 23.0)


def moisture_factor(acc_tsmd: float, max_def: float) -> float:
    """RothC moisture rate modifier (b) from the accumulated deficit."""
    if acc_tsmd > 0.444 * max_def:
        return 1.0
    return 0.2 + 0.8 * (max_def - acc_tsmd) / (max_def - 0.444 * max_def)


def cover_factor(vegetated: bool) -> float:
    """RothC plant-cover rate modifier (c)."""
    return 0.6 if vegetated else 1.0


def clay_split(clay_pct: float) -> tuple[float, float]:
    """Fractions of decomposed C lost as CO2 and retained as BIO+HUM."""
    x = 1.67 * (1.85 + 1.60 * np.exp(-0.0786 * clay_pct))
    return x / (x + 1.0), 1.0 / (x + 1.0)


def _step(pools, temp_c, rain_mm, pet_mm, vegetated, c_input, dpm_rpm,
          acc, max_def, clay_pct):
    dpm, rpm, bio, hum, iom = pools
    # running moisture deficit; bare soil cannot dry beyond max_def / 1.8
    acc = acc + (rain_mm - 0.75 * pet_mm)
    floor = max_def if vegetated else max_def / 1.8
    acc = min(0.0, max(floor, acc))

    rate = temp_factor(temp_c) * moisture_factor(acc, max_def) * cover_factor(vegetated) / 12.0
    d = [p * (1.0 - np.exp(-k * rate)) for p, k in
         zip((dpm, rpm, bio, hum), (K_DPM, K_RPM, K_BIO, K_HUM))]
    _, keep = clay_split(clay_pct)
    formed = sum(d) * keep
    dpm, rpm = dpm - d[0], rpm - d[1]
    bio = bio - d[2] + 0.46 * formed
    hum = hum - d[3] + 0.54 * formed
    dpm += c_input * dpm_rpm / (1.0 + dpm_rpm)
    rpm += c_input / (1.0 + dpm_rpm)
    return (dpm, rpm, bio, hum, iom), acc


def spin_up(initial_soc, climate, cover, inputs, clay_pct, depth_cm,
            dpm_rpm=1.44, years=300):
    """Initialise pools for a soil at its measured SOC under baseline management.

    Inverse approach for the inert pool (IOM):
      1. Run the active pools (DPM, RPM, BIO, HUM) to equilibrium under the
         baseline carbon inputs and this climate.
      2. Whatever measured SOC the active pools cannot account for is treated
         as inert organic matter: IOM = measured SOC - active equilibrium.
    This keeps baseline inputs realistic AND the baseline SOC flat
    (continuation of pre-project practice, as VM0042 assumes).

    Returns (pools, moisture deficit, iom_share).
    """
    max_def = max_tsmd(clay_pct, depth_cm)
    pools, acc = (0.0, 0.0, 0.0, 0.0, 0.0), 0.0
    for _ in range(years):
        for m in range(12):
            pools, acc = _step(pools, climate[m]["temp_c"], climate[m]["rain_mm"],
                               climate[m]["pet_mm"], cover[m], inputs[m],
                               dpm_rpm, acc, max_def, clay_pct)
    active = sum(pools[:4])
    iom = initial_soc - active
    if iom < 0:
        raise ValueError(
            f"Baseline inputs sustain {active:.1f} t C/ha, more than measured SOC "
            f"{initial_soc:.1f}; lower base_c_input or check the SOC measurement.")
    return pools[:4] + (iom,), acc, iom / initial_soc


def run(pools, acc, years, climate, cover, inputs, clay_pct, depth_cm, dpm_rpm=1.44,
        sample_month=7):
    """Run RothC forward. Returns total SOC sampled once a year.

    sample_month (0-based, default 7 = end of August) is the annual soil
    sampling point. Sampling just before the September green-manure
    incorporation keeps undecomposed fresh residue out of the credited
    stock change, which is the conservative choice.
    """
    max_def = max_tsmd(clay_pct, depth_cm)
    out = []
    for _ in range(years):
        for m in range(12):
            pools, acc = _step(pools, climate[m]["temp_c"], climate[m]["rain_mm"],
                               climate[m]["pet_mm"], cover[m], inputs[m],
                               dpm_rpm, acc, max_def, clay_pct)
            if m == sample_month:
                out.append(sum(pools))
    return np.array(out)
