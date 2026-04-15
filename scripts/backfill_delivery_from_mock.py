from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import Any

from app.config import PROJECT_ROOT, SupabaseSettings
from app.supabase_client import SupabaseClient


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
            item.get("productName")
            or ((item.get("offer") or {}).get("name"))
        )
        quantity = int(item.get("quantity") or 0)
        price = float(item.get("initialPrice") or 0.0)
        signature.append((name, quantity, price))
    return tuple(sorted(signature))


def _mock_key(row: dict[str, Any]) -> tuple[str, str, str, str, tuple[tuple[str, int, float], ...]]:
    return (
        _extract_first_name(row),
        _extract_last_name(row),
        _extract_phone(row),
        _extract_email(row),
        _item_signature(row.get("items", [])),
    )


def _payload_key(row: dict[str, Any]) -> tuple[str, str, str, str, tuple[tuple[str, int, float], ...]]:
    payload = row.get("raw_payload") or {}
    return (
        _extract_first_name(payload),
        _extract_last_name(payload),
        _extract_phone(payload),
        _extract_email(payload),
        _item_signature(payload.get("items", [])),
    )


async def main() -> None:
    mock_rows = json.loads((PROJECT_ROOT / "mock_orders.json").read_text(encoding="utf-8"))
    supabase = SupabaseClient(SupabaseSettings.from_env())
    rows = await supabase.fetch_orders_missing_delivery()

    mock_index: dict[
        tuple[str, str, str, str, tuple[tuple[str, int, float], ...]],
        list[dict[str, Any]],
    ] = defaultdict(list)
    for row in mock_rows:
        mock_index[_mock_key(row)].append(row)

    matched: list[dict[str, Any]] = []
    unmatched_rows: list[dict[str, Any]] = []
    for row in rows:
        key = _payload_key(row)
        candidates = mock_index.get(key, [])
        if not candidates:
            unmatched_rows.append(row)
            continue

        candidate = candidates[0]
        delivery_address = ((candidate.get("delivery") or {}).get("address") or {})
        city = delivery_address.get("city")
        address = delivery_address.get("text")
        if not city and not address:
            unmatched_rows.append(row)
            continue

        matched.append(
            {
                "retailcrm_order_id": row["retailcrm_order_id"],
                "city": city,
                "address": address,
            }
        )

    if unmatched_rows and len(unmatched_rows) == len(mock_rows):
        remaining_mock_rows = [
            row
            for row in mock_rows
            if ((row.get("delivery") or {}).get("address") or {}).get("city")
            or ((row.get("delivery") or {}).get("address") or {}).get("text")
        ]
        for supabase_row, mock_row in zip(
            sorted(unmatched_rows, key=lambda row: int(row["retailcrm_order_id"])),
            remaining_mock_rows,
            strict=False,
        ):
            delivery_address = ((mock_row.get("delivery") or {}).get("address") or {})
            matched.append(
                {
                    "retailcrm_order_id": supabase_row["retailcrm_order_id"],
                    "city": delivery_address.get("city"),
                    "address": delivery_address.get("text"),
                }
            )
        unmatched_rows = []

    await supabase.upsert_orders(matched)
    unmatched = [int(row["retailcrm_order_id"]) for row in unmatched_rows]

    print(f"Rows missing delivery: {len(rows)}")
    print(f"Backfilled: {len(matched)}")
    print(f"Unmatched: {len(unmatched)}")
    if unmatched:
        print("Unmatched retailcrm_order_id values:", ", ".join(map(str, unmatched[:20])))
        if len(unmatched) > 20:
            print(f"... and {len(unmatched) - 20} more")


if __name__ == "__main__":
    asyncio.run(main())
