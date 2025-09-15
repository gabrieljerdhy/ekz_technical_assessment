from __future__ import annotations

from decimal import Decimal, ROUND_FLOOR
from typing import Optional, Tuple

from .rules import resolve_margin_and_extra_cost


def compute_total_cost(cost: Decimal, shipping_tier_cost: Optional[Decimal], extra_cost: Decimal) -> Decimal:
    shipping = Decimal("0") if shipping_tier_cost is None else shipping_tier_cost
    return (cost + shipping + extra_cost).quantize(Decimal("0.01"))


def compute_price(
    *,
    cost: Decimal,
    vendor: str,
    category: Optional[str],
    brand: Optional[str],
    shipping_tier_cost: Optional[Decimal],
) -> dict:
    margin, extra_cost, source = resolve_margin_and_extra_cost(
        vendor=vendor, category=category, brand=brand, shipping_tier_cost=shipping_tier_cost
    )
    total_cost = compute_total_cost(cost, shipping_tier_cost, extra_cost)

    raw_price = (total_cost / (Decimal("1") - margin))

    final_price = apply_retail_rounding(raw_price)

    return {
        "total_cost": total_cost,
        "target_margin": margin,
        "target_source": source,
        "extra_cost": extra_cost,
        "raw_price": raw_price,
        "final_price": final_price,
    }


def apply_retail_rounding(value: Decimal) -> Decimal:
    """Rounding policy:
    - Adjust the whole number to the nearest lower odd number (e.g., 200 -> 199, 202 -> 201)
    - If the decimal part of the original value is >= 0.50 -> set decimals to .95
      else -> set decimals to .45
    """
    # floor integer part first
    floor_int = int(value.to_integral_value(rounding=ROUND_FLOOR))
    odd_int = floor_int if floor_int % 2 == 1 else max(1, floor_int - 1)

    frac = value - Decimal(floor_int)
    decimals = Decimal("0.95") if frac >= Decimal("0.50") else Decimal("0.45")

    return (Decimal(odd_int) + decimals).quantize(Decimal("0.01"))

