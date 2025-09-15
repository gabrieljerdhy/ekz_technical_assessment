from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Iterable, Mapping

from sqlalchemy import (
    MetaData,
    Table,
    Column,
    String,
    Numeric,
    create_engine,
    text,
)
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Engine

from .config import DB_URL


metadata = MetaData()

repriced_products = Table(
    "repriced_products",
    metadata,
    Column("sku", String, primary_key=True),
    Column("vendor", String, nullable=False),
    Column("brand", String, nullable=True),
    Column("category", String, nullable=True),
    Column("cost", Numeric(12, 2), nullable=False),
    Column("shipping_tier_cost", Numeric(12, 2), nullable=True),
    Column("extra_cost", Numeric(12, 2), nullable=False),
    Column("target_margin", Numeric(5, 4), nullable=False),
    Column("target_source", String, nullable=False),
    Column("total_cost", Numeric(12, 2), nullable=False),
    Column("price", Numeric(12, 2), nullable=False),
    Column("updated_at", String, nullable=False),
)


def get_engine(url: str = DB_URL) -> Engine:
    return create_engine(url, future=True)


def init_db(engine: Engine) -> None:
    metadata.create_all(engine)


def upsert_products(engine: Engine, items: Iterable[Mapping[str, object]]) -> None:
    """Upsert records into repriced_products keyed by sku."""
    now = datetime.utcnow().isoformat()
    rows = []
    for it in items:
        rows.append(
            {
                "sku": it["sku"],
                "vendor": it["vendor"],
                "brand": it.get("brand"),
                "category": it.get("category"),
                "cost": Decimal(str(it["cost"])),
                "shipping_tier_cost": None if it.get("shipping_tier_cost") is None else Decimal(
                    str(it["shipping_tier_cost"])
                ),
                "extra_cost": Decimal(str(it["extra_cost"])),
                "target_margin": Decimal(str(it["target_margin"])),
                "target_source": str(it["target_source"]),
                "total_cost": Decimal(str(it["total_cost"])),
                "price": Decimal(str(it["final_price"])),
                "updated_at": now,
            }
        )

    with engine.begin() as conn:
        stmt = sqlite_insert(repriced_products).values(rows)
        update_cols = {c.name: c for c in stmt.excluded if c.name != "sku"}
        upsert_stmt = stmt.on_conflict_do_update(index_elements=[repriced_products.c.sku], set_=update_cols)
        conn.execute(upsert_stmt)

