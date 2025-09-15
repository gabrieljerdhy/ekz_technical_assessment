from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, List, Optional

import httpx

from .config import API_BASE_URL, auth_headers


@dataclass
class Vendor:
    vendor_id: int
    name: str


class ApiClient:
    def __init__(
        self, base_url: str = API_BASE_URL, headers: Optional[Dict[str, str]] = None
    ):
        self.base_url = base_url.rstrip("/")
        self.headers = headers or auth_headers()
        self._client = httpx.Client(
            base_url=self.base_url, headers=self.headers, timeout=30.0
        )

    def close(self) -> None:
        self._client.close()

    def get_vendors(self) -> List[Vendor]:
        r = self._client.get("/vendors/")
        r.raise_for_status()
        data = r.json()["data"]
        return [Vendor(**v) for v in data]

    def get_products(self, vendor_id: int) -> List[Dict[str, Any]]:
        r = self._client.get("/products/", params={"vendor_id": vendor_id})
        r.raise_for_status()
        return r.json()["data"]

    def get_categories(self, vendor_id: int) -> Dict[int, str]:
        r = self._client.get("/categories/", params={"vendor_id": vendor_id})
        r.raise_for_status()
        data = r.json()["data"]
        return {c["category_id"]: c["name"] for c in data}

    def get_brands(self, vendor_id: int) -> Dict[int, str]:
        r = self._client.get("/brands/", params={"vendor_id": vendor_id})
        r.raise_for_status()
        data = r.json()["data"]
        return {b["brand_id"]: b["name"] for b in data}

    def get_shipping_tiers(self, vendor_id: int) -> Dict[int, Decimal]:
        r = self._client.get(f"/vendors/{vendor_id}/shipping-tiers")
        r.raise_for_status()
        data = r.json()["data"]
        return {s["shipping_tier_id"]: Decimal(str(s["shipping_cost"])) for s in data}

    def get_vendor_map(self) -> Dict[int, str]:
        vendors = self.get_vendors()
        return {v.vendor_id: v.name for v in vendors}

    def get_enriched_products(
        self, vendor_id: int, vendor_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Fetch vendor products and enrich with readable names and shipping cost.
        Returns list of dicts:
          {sku, cost: Decimal, vendor: str, brand: str, category: str, shipping_tier_cost: Optional[Decimal]}
        """
        products = self.get_products(vendor_id)
        brand_map = self.get_brands(vendor_id)
        cat_map = self.get_categories(vendor_id)
        ship_map = self.get_shipping_tiers(vendor_id)

        records: List[Dict[str, Any]] = []
        for p in products:
            sku = p["sku"]
            cost = Decimal(str(p["cost"]))
            brand_name = (
                brand_map.get(p["brand_id"]) if p.get("brand_id") is not None else None
            )
            category_name = (
                cat_map.get(p["category_id"])
                if p.get("category_id") is not None
                else None
            )
            shipping_cost = None
            if p.get("shipping_tier_id") is not None:
                shipping_cost = ship_map.get(
                    p["shipping_tier_id"]
                )  # may still be None if mapping missing
            records.append(
                {
                    "sku": sku,
                    "cost": cost,
                    "vendor": vendor_name if vendor_name else str(vendor_id),
                    "brand": brand_name,
                    "category": category_name,
                    "shipping_tier_cost": shipping_cost,
                }
            )
        return records
