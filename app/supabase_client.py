from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from app.config import SupabaseSettings


class SupabaseClient:
    def __init__(self, settings: SupabaseSettings) -> None:
        self.settings = settings
        self.base_headers = {
            "apikey": settings.service_role_key,
            "Authorization": f"Bearer {settings.service_role_key}",
            "Content-Type": "application/json",
        }

    async def upsert_orders(self, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        url = (
            f"{self.settings.url}/rest/v1/orders"
            "?on_conflict=retailcrm_order_id"
        )
        headers = {
            **self.base_headers,
            "Prefer": "resolution=merge-duplicates,return=minimal",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=rows)
            response.raise_for_status()

    async def fetch_orders_missing_delivery(self) -> list[dict[str, Any]]:
        url = (
            f"{self.settings.url}/rest/v1/orders"
            "?select=retailcrm_order_id,order_number,created_at,city,address,raw_payload"
            "&or=(city.is.null,address.is.null)"
            "&order=retailcrm_order_id.asc"
        )
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.base_headers)
            response.raise_for_status()
            return response.json()

    async def fetch_order_delivery_by_retailcrm_id(
        self, retailcrm_order_id: int
    ) -> dict[str, Any] | None:
        url = (
            f"{self.settings.url}/rest/v1/orders"
            f"?select=retailcrm_order_id,city,address"
            f"&retailcrm_order_id=eq.{retailcrm_order_id}"
            "&limit=1"
        )
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.base_headers)
            response.raise_for_status()
            rows: list[dict[str, Any]] = response.json()
        return rows[0] if rows else None

    async def fetch_orders_for_dashboard(
        self, days: int = 30
    ) -> list[dict[str, Any]]:
        url = (
            f"{self.settings.url}/rest/v1/orders"
            "?select=retailcrm_order_id,order_number,status,total_sum,created_at,city,address"
            "&order=created_at.asc"
        )
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, headers=self.base_headers)
            response.raise_for_status()
            rows: list[dict[str, Any]] = response.json()

        if days <= 0:
            return rows

        cutoff = datetime.utcnow().date().toordinal() - days
        filtered: list[dict[str, Any]] = []
        for row in rows:
            created_at = row.get("created_at")
            if not created_at:
                continue
            parsed = datetime.fromisoformat(
                created_at.replace("Z", "+00:00")
            ).date()
            if parsed.toordinal() >= cutoff:
                filtered.append(row)
        return filtered
