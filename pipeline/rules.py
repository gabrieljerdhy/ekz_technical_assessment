from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional, Tuple

from .config import DEFAULT_TARGET_MARGIN


@dataclass(frozen=True)
class VendorRule:
    extra_cost: Decimal
    target_margin: Decimal


# Vendor rules
VENDOR_RULES: dict[str, VendorRule] = {
    "Evergreen Merchants": VendorRule(extra_cost=Decimal("15"), target_margin=Decimal("0.16")),
    "Titan Labs": VendorRule(extra_cost=Decimal("20"), target_margin=Decimal("0.20")),
    "Prime Distributors": VendorRule(extra_cost=Decimal("10"), target_margin=Decimal("0.15")),
    "Pacific Supply Group": VendorRule(extra_cost=Decimal("0"), target_margin=Decimal("0.16")),
    "Brightside Trading": VendorRule(extra_cost=Decimal("10"), target_margin=Decimal("0.15")),
}

# Default category rules (target margin only)
CATEGORY_RULES: dict[str, Decimal] = {
    "Automotive & Industrial": Decimal("0.30"),
    "Electronics": Decimal("0.35"),
    "Toys & Kids": Decimal("0.25"),
    "Beauty & Health": Decimal("0.20"),
    "Furniture & Home": Decimal("0.25"),
}

@dataclass(frozen=True)
class VendorCategoryRule:
    vendor: str
    category: str
    target_margin: Decimal
    # Replacement extra cost (not delta). If waived, set to Decimal(0)
    extra_cost_replacement: Decimal


# Vendor-category overrides (replace vendor rules and default category rules)
# Note: Titan Labs Electronics has extra cost replacement = 10, per README example
VENDOR_CATEGORY_RULES: list[VendorCategoryRule] = [
    VendorCategoryRule(
        vendor="Evergreen Merchants",
        category="Automotive & Industrial",
        target_margin=Decimal("0.35"),
        extra_cost_replacement=Decimal("0"),  # waived
    ),
    VendorCategoryRule(
        vendor="Titan Labs",
        category="Electronics",
        target_margin=Decimal("0.40"),
        extra_cost_replacement=Decimal("10"),  # replace +20 with +10
    ),
    VendorCategoryRule(
        vendor="Prime Distributors",
        category="Toys & Kids",
        target_margin=Decimal("0.30"),
        extra_cost_replacement=Decimal("10"),
    ),
    VendorCategoryRule(
        vendor="Pacific Supply Group",
        category="Furniture & Home",
        target_margin=Decimal("0.35"),
        extra_cost_replacement=Decimal("20"),
    ),
]

# Brand rules apply ONLY when shipping tier cost is null; override target margin only
BRAND_RULES: dict[str, Decimal] = {
    "StoneBridge": Decimal("0.60"),
    "BrightLeaf": Decimal("0.60"),
    "Night Owl": Decimal("0.50"),
    "SilverFox": Decimal("0.45"),
    "Blue Horizon": Decimal("0.40"),
    "StormForge": Decimal("0.35"),
    "RapidStream": Decimal("0.50"),
}


def resolve_margin_and_extra_cost(
    *, vendor: str, category: Optional[str], brand: Optional[str], shipping_tier_cost: Optional[Decimal]
) -> Tuple[Decimal, Decimal, str]:
    """
    Resolve target margin and extra cost according to the hierarchy:
    1) If shipping_tier_cost is None and brand is in BRAND_RULES -> use brand margin (override only)
    2) Vendor-category rule if both vendor+category match
    3) Default category rule if category listed
    4) Vendor rule if vendor listed (and category not listed)
    5) Default margin otherwise

    Extra cost determination:
    - Start with vendor extra cost if vendor rule exists, else 0
    - If vendor-category rule matches, replace extra cost with its replacement value (may be 0)
    - Brand rule does NOT affect extra cost
    """
    source = "default"

    # Base extra cost from vendor rule (or 0 if no vendor rule)
    vendor_rule = VENDOR_RULES.get(vendor)
    extra_cost = vendor_rule.extra_cost if vendor_rule else Decimal("0")

    # If shipping tier is null and brand matches -> override margin with brand, keep extra cost
    if shipping_tier_cost is None and brand and (brand in BRAND_RULES):
        margin = BRAND_RULES[brand]
        source = f"brand:{brand}"
        # But still check vendor-category for extra cost replacement only
        if vendor and category:
            vcr = _match_vendor_category_rule(vendor, category)
            if vcr:
                extra_cost = vcr.extra_cost_replacement
        return margin, extra_cost, source

    # Vendor-category override
    if vendor and category:
        vcr = _match_vendor_category_rule(vendor, category)
        if vcr:
            return vcr.target_margin, vcr.extra_cost_replacement, f"vendor_category:{vendor}|{category}"

    # Default category rule
    if category and (category in CATEGORY_RULES):
        margin = CATEGORY_RULES[category]
        return margin, extra_cost, f"category:{category}"

    # Vendor rule fallback
    if vendor_rule:
        return vendor_rule.target_margin, extra_cost, f"vendor:{vendor}"

    # Default margin
    return DEFAULT_TARGET_MARGIN, extra_cost, source


def _match_vendor_category_rule(vendor: str, category: str) -> Optional[VendorCategoryRule]:
    for r in VENDOR_CATEGORY_RULES:
        if r.vendor == vendor and r.category == category:
            return r
    return None

