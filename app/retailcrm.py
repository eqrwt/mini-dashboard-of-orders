from __future__ import annotations

from typing import Any

import httpx

from app.config import RetailCRMSettings


class RetailCRMClient:
    def __init__(self, settings: RetailCRMSettings) -> None:
        self.settings = settings

    async def create_order(self, order_payload: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "site": self.settings.site,
            "order": order_payload,
        }
        url = f"{self.settings.base_url}/api/v5/orders/create"
        params = {"apiKey": self.settings.api_key}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, params=params, json=payload)
            response.raise_for_status()
            data = response.json()
            if not data.get("success"):
                raise RuntimeError(f"RetailCRM create failed: {data}")
            return data

    async def list_orders(self, page: int = 1, limit: int = 100) -> dict[str, Any]:
        url = f"{self.settings.base_url}/api/v5/orders"
        params = {
            "apiKey": self.settings.api_key,
            "page": page,
            "limit": limit,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            if not data.get("success"):
                raise RuntimeError(f"RetailCRM list failed: {data}")
            return data
