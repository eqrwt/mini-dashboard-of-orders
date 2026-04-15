from __future__ import annotations

import asyncio
import json
from typing import Any

from app.config import PROJECT_ROOT, RetailCRMSettings
from app.retailcrm import RetailCRMClient


def map_order(raw: dict[str, Any]) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    for item in raw.get("items", []):
        # RetailCRM accepts offer objects more reliably than raw productName.
        items.append(
            {
                "offer": {"name": item.get("productName", "Product")},
                "quantity": int(item.get("quantity") or 1),
                "initialPrice": float(item.get("initialPrice") or 0),
            }
        )

    utm_source = (raw.get("customFields") or {}).get("utm_source")
    payload = {
        "firstName": raw.get("firstName"),
        "lastName": raw.get("lastName"),
        "phone": raw.get("phone"),
        "email": raw.get("email"),
        # Do not send orderType/orderMethod/status by default.
        # These classifier codes vary across demo accounts and can cause 400.
        "items": items,
        "customerComment": f"Source: mock_orders.json, utm={utm_source}",
    }
    if raw.get("delivery"):
        payload["delivery"] = raw["delivery"]
    return payload


async def main() -> None:
    file_path = PROJECT_ROOT / "mock_orders.json"
    if not file_path.exists():
        raise FileNotFoundError("mock_orders.json not found in project root")

    rows = json.loads(file_path.read_text(encoding="utf-8"))
    client = RetailCRMClient(RetailCRMSettings.from_env())
    created = 0
    failed = 0

    for idx, raw in enumerate(rows, start=1):
        payload = map_order(raw)
        try:
            await client.create_order(payload)
            created += 1
            print(f"[{idx}] created")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"[{idx}] failed: {exc}")

    print(f"\nImport complete. created={created}, failed={failed}, total={len(rows)}")


if __name__ == "__main__":
    asyncio.run(main())
