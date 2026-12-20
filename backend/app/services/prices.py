"""Quoted prices to a price per kg."""
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from app.models.market import PriceSample

UNIT_KG = {"kg": Decimal(1), "t": Decimal(1000), "tonne": Decimal(1000)}


def per_kg(s: PriceSample) -> Optional[Decimal]:
    """FR-048: None when the quoted unit has no verified conversion."""
    factor = UNIT_KG.get(s.unit.lower()) or s.conversion_factor
    return (s.amount / factor).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP) if factor else None
