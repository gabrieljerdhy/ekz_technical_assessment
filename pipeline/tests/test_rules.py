from decimal import Decimal

from pipeline.rules import resolve_margin_and_extra_cost


def test_brand_override_when_shipping_null():
    margin, extra, source = resolve_margin_and_extra_cost(
        vendor="Titan Labs",
        category="Electronics",
        brand="StoneBridge",
        shipping_tier_cost=None,
    )
    # brand overrides margin to 60%, extra cost from vendor-category replacement (10)
    assert margin == Decimal("0.60")
    assert extra == Decimal("10")
    assert source.startswith("brand:")


def test_default_category_applies_when_no_vendor_category():
    margin, extra, source = resolve_margin_and_extra_cost(
        vendor="Brightside Trading",
        category="Electronics",
        brand="Other",
        shipping_tier_cost=Decimal("10"),
    )
    assert margin == Decimal("0.35")  # default category rule
    assert extra == Decimal("10")  # vendor extra cost still applies
    assert source.startswith("category:")


def test_vendor_rule_fallback_when_category_missing():
    margin, extra, source = resolve_margin_and_extra_cost(
        vendor="Prime Distributors",
        category="UnknownCategory",
        brand=None,
        shipping_tier_cost=Decimal("10"),
    )
    assert margin == Decimal("0.15")
    assert extra == Decimal("10")
    assert source.startswith("vendor:")
