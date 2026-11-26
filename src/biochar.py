"""VM0044 leg: biochar from Burley / FCV tobacco stalks.

Chain per tonne of dry stalk:
  biochar (t)      = stalk x biochar_yield
  stable C (t)     = biochar x C content x permanence (fraction left after 100 yr)
  gross CO2 (t)    = stable C x 44/12
  net CO2 (t)      = gross x (1 - project emission share) x (1 - buffer)

The Excel model recomputes this from the same register values; a check
in the workbook confirms both give the same factor.
"""
CO2_PER_C = 44.0 / 12.0


def tco2_per_t_stalk(p: dict) -> float:
    """Net creditable t CO2 per tonne of dry stalk pyrolysed."""
    stable_c = p["biochar_yield"] * p["biochar_c_content"] * p["biochar_permanence"]
    gross = stable_c * CO2_PER_C
    return gross * (1.0 - p["biochar_project_em_share"]) * (1.0 - p["biochar_buffer"])


def stalk_t_per_ha(p: dict) -> float:
    """Dry stalk collected per hectare of tobacco."""
    return p["stalk_dm_t_ha"] * p["stalk_collection_rate"]


def biochar_rate_t_ha(p: dict) -> float:
    """Biochar returned per hectare if applied back to the same fields.

    Field trials on flue-cured tobacco found rates above 0.9 t/ha could
    inhibit growth, so the model checks this stays at or below that.
    """
    return stalk_t_per_ha(p) * p["biochar_yield"]
