"""Published province centres for public maps. They are approximate on purpose and never come from a farm's private pin (SEC-19)."""
from typing import Optional

CENTRES: dict[str, tuple[float, float]] = {
    "banteay meanchey": (13.67, 102.90), "battambang": (12.95, 103.00), "kampong cham": (12.05, 105.40), "kampong chhnang": (12.15, 104.55),
    "kampong speu": (11.50, 104.20), "kampong thom": (12.80, 105.05), "kampot": (10.80, 104.30), "kandal": (11.35, 105.10), "kep": (10.50, 104.33),
    "koh kong": (11.55, 103.40), "kratie": (12.65, 106.05), "mondulkiri": (12.60, 107.00), "oddar meanchey": (14.15, 103.70), "pailin": (12.87, 102.62),
    "phnom penh": (11.56, 104.92), "preah sihanouk": (10.75, 103.75), "preah vihear": (13.80, 105.05), "prey veng": (11.40, 105.45), "pursat": (12.30, 103.60),
    "ratanakiri": (13.75, 107.05), "siem reap": (13.55, 103.95), "stung treng": (13.70, 106.15), "svay rieng": (11.15, 105.85), "takeo": (10.95, 104.80),
    "tboung khmum": (11.95, 105.90),
}


def centre(province: str) -> Optional[tuple[float, float]]:
    return CENTRES.get(province.strip().lower())
