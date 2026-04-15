from __future__ import annotations

import asyncio
from typing import Any

from app.config import RetailCRMSettings, SupabaseSettings
from app.retailcrm import RetailCRMClient
from app.supabase_client import SupabaseClient


def map_retail_order(order: dict[str, Any]) -> dict[str, Any]:
    customer = order.get("customer", {})
    address = ((order.get("delivery") or {}).get("address") or {})
    return {
        "retailcrm_order_id": order.get("id"),
        "order_number": str(order.get("number") or ""),
        "status": order.get("status"),
        "total_sum": float(order.get("totalSumm") or 0.0),
        "created_at": order.get("createdAt"),
        "first_name": customer.get("firstName") or order.get("firstName"),
        "last_name": customer.get("lastName") or order.get("lastName"),
        "phone": customer.get("phones", [{}])[0].get("number")
        if customer.get("phones")
        else order.get("phone"),
        "email": customer.get("email") or order.get("email"),
        "city": address.get("city"),
        "address": address.get("text"),
        "raw_payload": order,
    }


async def main() -> None:
    retail = RetailCRMClient(RetailCRMSettings.from_env())
    supabase = SupabaseClient(SupabaseSettings.from_env())

    page = 1
    total = 0
    while True:
        data = await retail.list_orders(page=page, limit=100)
        orders = data.get("orders", [])
        if not orders:
            break

        rows = [map_retail_order(order) for order in orders if order.get("id")]
        await supabase.upsert_orders(rows)
        total += len(rows)
        print(f"Synced page={page}, rows={len(rows)}")
        page += 1

        if page > (data.get("pagination", {}).get("totalPageCount", 1)):
            break

    print(f"Sync complete. upserted={total}")


if __name__ == "__main__":
    asyncio.run(main())
