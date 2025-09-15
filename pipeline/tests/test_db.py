from decimal import Decimal

from sqlalchemy import select

from pipeline.db import get_engine, init_db, repriced_products, upsert_products


def test_upsert_products_sqlite_memory():
    engine = get_engine("sqlite:///:memory:")
    init_db(engine)

    row1 = {
        "sku": "ABC-1",
        "vendor": "Titan Labs",
        "brand": "StoneBridge",
        "category": "Electronics",
        "cost": Decimal("100.00"),
        "shipping_tier_cost": Decimal("5.00"),
        "extra_cost": Decimal("10.00"),
        "target_margin": Decimal("0.40"),
        "target_source": "vendor_category: Titan Labs|Electronics",
        "total_cost": Decimal("115.00"),
        "final_price": Decimal("189.95"),
    }
    upsert_products(engine, [row1])

    with engine.begin() as conn:
        found = conn.execute(select(repriced_products)).fetchall()
        assert len(found) == 1
        assert found[0].sku == "ABC-1"
        assert str(found[0].price) == "189.95"

    # Update price and upsert again
    row1_update = {**row1, "final_price": Decimal("199.45")}
    upsert_products(engine, [row1_update])

    with engine.begin() as conn:
        found = conn.execute(select(repriced_products)).fetchall()
        assert len(found) == 1
        assert str(found[0].price) == "199.45"
