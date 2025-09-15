from decimal import Decimal

from pipeline.pricing import apply_retail_rounding, compute_price


def test_rounding_lower_to_odd_and_decimal_95():
    # 200.70 -> whole 199, decimal .95 -> 199.95
    v = apply_retail_rounding(Decimal("200.70"))
    assert v == Decimal("199.95")


def test_rounding_lower_to_odd_and_decimal_45():
    # 200.49 -> whole 199, decimal .45 -> 199.45
    v = apply_retail_rounding(Decimal("200.49"))
    assert v == Decimal("199.45")


def test_compute_price_simple_vendor_category_override():
    res = compute_price(
        cost=Decimal("100"),
        vendor="Titan Labs",
        category="Electronics",
        brand="SomeBrand",
        shipping_tier_cost=Decimal("5"),
    )
    # vendor-category rule: margin 40%, extra cost 10, shipping 5
    assert res["target_margin"] == Decimal("0.40")
    assert res["extra_cost"] == Decimal("10")
    assert res["total_cost"] == Decimal("115.00")
    # Raw price = 115 / 0.6 = 191.666..., round -> 191.95 (.66>=.5, odd=191)
    assert res["final_price"] == Decimal("191.95")
