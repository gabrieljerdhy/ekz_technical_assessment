from __future__ import annotations

from typing import Any, Dict, List
from decimal import Decimal

from prefect import flow, task, get_run_logger

from .api_client import ApiClient
from .pricing import compute_price
from .db import get_engine, init_db, upsert_products


@task
def t_fetch_vendors() -> List[Dict[str, Any]]:
    client = ApiClient()
    try:
        vendors = client.get_vendors()
        return [{"vendor_id": v.vendor_id, "name": v.name} for v in vendors]
    finally:
        client.close()


@task
def t_fetch_enriched_products(vendor_id: int, vendor_name: str) -> List[Dict[str, Any]]:
    client = ApiClient()
    try:
        return client.get_enriched_products(vendor_id, vendor_name)
    finally:
        client.close()


@task
def t_transform(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for r in records:
        pricing = compute_price(
            cost=Decimal(str(r["cost"])),
            vendor=r["vendor"],
            category=r.get("category"),
            brand=r.get("brand"),
            shipping_tier_cost=r.get("shipping_tier_cost"),
        )
        o = {**r, **pricing}
        out.append(o)
    return out


@task
def t_load(records: List[Dict[str, Any]]) -> int:
    engine = get_engine()
    init_db(engine)
    upsert_products(engine, records)
    return len(records)


@flow(name="repricing-pipeline")
def run_repricing_pipeline() -> None:
    logger = get_run_logger()
    vendors = t_fetch_vendors()
    processed = 0
    for v in vendors:
        vendor_id = v["vendor_id"]
        vendor_name = v["name"]
        logger.info(f"Processing vendor {vendor_name} (id={vendor_id})")
        raw = t_fetch_enriched_products(vendor_id, vendor_name)
        transformed = t_transform(raw)
        processed += t_load(transformed)
    logger.info(f"Processed {processed} products in total.")


if __name__ == "__main__":
    run_repricing_pipeline()

