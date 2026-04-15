from __future__ import annotations

import json
from typing import Any

import httpx

from app.config import RetailCRMSettings


class RetailCRMClient:
    def __init__(self, settings: RetailCRMSettings) -> None:
        self.settings = settings

    async def _post_form(
        self,
        url: str,
        payload: dict[str, Any],
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        request_params = {"apiKey": self.settings.api_key, **(params or {})}
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, params=request_params, data=payload)
            try:
                data = response.json()
            except ValueError:
                data = {"raw": response.text}

            if response.status_code >= 400:
                raise RuntimeError(
                    f"RetailCRM request failed (status={response.status_code}): {data}"
                )
            if not data.get("success"):
                raise RuntimeError(f"RetailCRM request failed: {data}")
            return data

    async def create_order(self, order_payload: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "site": self.settings.site,
            # RetailCRM expects "order" as a JSON string in form data.
            "order": json.dumps(order_payload, ensure_ascii=False),
        }
        url = f"{self.settings.base_url}/api/v5/orders/create"
        return await self._post_form(url, payload)

    async def edit_order(
        self, order_id: int, order_payload: dict[str, Any]
    ) -> dict[str, Any]:
        payload = {
            "site": self.settings.site,
            "by": "id",
            "order": json.dumps(order_payload, ensure_ascii=False),
        }
        url = f"{self.settings.base_url}/api/v5/orders/{order_id}/edit"
        return await self._post_form(url, payload)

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
