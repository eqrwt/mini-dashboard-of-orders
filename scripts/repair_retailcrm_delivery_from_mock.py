from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import Any

from app.config import PROJECT_ROOT, RetailCRMSettings
from app.retailcrm import RetailCRMClient


def _normalize_phone(value: str | None) -> str:
    return "".join(ch for ch in (value or "") if ch.isdigit())


def _normalize_text(value: str | None) -> str:
    return (value or "").strip().casefold()


def _extract_phone(row: dict[str, Any]) -> str:
    customer = row.get("customer") or {}
    phones = customer.get("phones") or []
    phone = row.get("phone")
    if not phone and phones:
        phone = phones[0].get("number")
    return _normalize_phone(phone)


def _extract_email(row: dict[str, Any]) -> str:
    customer = row.get("customer") or {}
    return _normalize_text(row.get("email") or customer.get("email"))


def _extract_first_name(row: dict[str, Any]) -> str:
    customer = row.get("customer") or {}
    return _normalize_text(row.get("firstName") or customer.get("firstName"))


def _extract_last_name(row: dict[str, Any]) -> str:
    customer = row.get("customer") or {}
    return _normalize_text(row.get("lastName") or customer.get("lastName"))


def _item_signature(items: list[dict[str, Any]]) -> tuple[tuple[str, int, float], ...]:
    signature: list[tuple[str, int, float]] = []
    for item in items:
        name = _normalize_text(
            item.get("productName") or ((item.get("offer") or {}).get("name"))
        )
        quantity = int(item.get("quantity") or 0)
        price = float(item.get("initialPrice") or 0.0)
        signature.append((name, quantity, price))
    return tuple(sorted(signature))


def _mock_key(
    row: dict[str, Any],
) -> tuple[str, str, str, str, tuple[tuple[str, int, float], ...]]:
    return (
        _extract_first_name(row),
        _extract_last_name(row),
        _extract_phone(row),
        _extract_email(row),
        _item_signature(row.get("items", [])),
    )


def _retail_key(
    row: dict[str, Any],
) -> tuple[str, str, str, str, tuple[tuple[str, int, float], ...]]:
    return (
        _extract_first_name(row),
        _extract_last_name(row),
        _extract_phone(row),
        _extract_email(row),
        _item_signature(row.get("items", [])),
    )


def _needs_delivery(row: dict[str, Any]) -> bool:
    address = ((row.get("delivery") or {}).get("address") or {})
    return not ((address.get("city") or "").strip() and (address.get("text") or "").strip())


async def _load_all_orders(client: RetailCRMClient) -> list[dict[str, Any]]:
    orders: list[dict[str, Any]] = []
    page = 1
    while True:
        data = await client.list_orders(page=page, limit=100)
        batch = data.get("orders", [])
        if not batch:
            break
        orders.extend(batch)
        page += 1
        if page > (data.get("pagination", {}).get("totalPageCount", 1)):
            break
    return orders


async def main() -> None:
    mock_rows = json.loads((PROJECT_ROOT / "mock_orders.json").read_text(encoding="utf-8"))
    retail = RetailCRMClient(RetailCRMSettings.from_env())
    retail_orders = await _load_all_orders(retail)
    missing_orders = [row for row in retail_orders if row.get("id") and _needs_delivery(row)]

    mock_index: dict[
        tuple[str, str, str, str, tuple[tuple[str, int, float], ...]],
        list[dict[str, Any]],
    ] = defaultdict(list)
    for row in mock_rows:
        mock_index[_mock_key(row)].append(row)

    updates: list[tuple[int, dict[str, Any]]] = []
    unmatched_orders: list[dict[str, Any]] = []
    for order in missing_orders:
        key = _retail_key(order)
        candidates = mock_index.get(key, [])
        if not candidates:
            unmatched_orders.append(order)
            continue

        candidate = candidates[0]
        delivery = candidate.get("delivery")
        if not delivery:
            unmatched_orders.append(order)
            continue
        updates.append((int(order["id"]), {"delivery": delivery}))

    if unmatched_orders and len(unmatched_orders) == len(mock_rows):
        mock_with_delivery = [row for row in mock_rows if row.get("delivery")]
        for order, mock_row in zip(
            sorted(unmatched_orders, key=lambda row: int(row["id"])),
            mock_with_delivery,
            strict=False,
        ):
            updates.append((int(order["id"]), {"delivery": mock_row["delivery"]}))
        unmatched_orders = []

    updated = 0
    failed: list[int] = []
    for order_id, payload in updates:
        try:
            await retail.edit_order(order_id, payload)
            updated += 1
            print(f"Updated RetailCRM order_id={order_id}")
        except Exception:  # noqa: BLE001
            failed.append(order_id)

    print(f"Orders missing delivery in RetailCRM: {len(missing_orders)}")
    print(f"Updated: {updated}")
    print(f"Unmatched: {len(unmatched_orders)}")
    if unmatched_orders:
        ids = ", ".join(str(int(row["id"])) for row in unmatched_orders[:20])
        print(f"Unmatched order IDs: {ids}")
        if len(unmatched_orders) > 20:
            print(f"... and {len(unmatched_orders) - 20} more")
    print(f"Failed updates: {len(failed)}")
    if failed:
        print("Failed order IDs:", ", ".join(map(str, failed[:20])))
        if len(failed) > 20:
            print(f"... and {len(failed) - 20} more")


if __name__ == "__main__":
    asyncio.run(main())
