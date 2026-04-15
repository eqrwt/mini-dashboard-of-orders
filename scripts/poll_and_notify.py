from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx

from app.config import (
    PROJECT_ROOT,
    RetailCRMSettings,
    SupabaseSettings,
    TelegramSettings,
)
from app.retailcrm import RetailCRMClient
from app.supabase_client import SupabaseClient

STATE_FILE = PROJECT_ROOT / "data/notified_orders.json"


def load_notified() -> set[int]:
    if not STATE_FILE.exists():
        return set()
    data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {int(item) for item in data}


def save_notified(ids: set[int]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(
        json.dumps(sorted(ids), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def build_message(order: dict[str, Any], city: str, address_text: str) -> str:
    amount = float(order.get("totalSumm") or 0.0)
    oid = order.get("id")
    number = order.get("number")
    first_name = order.get("firstName") or ""
    last_name = order.get("lastName") or ""
    status = order.get("status") or "unknown"
    return (
        f"High-value order detected\n"
        f"Order ID: {oid}\n"
        f"Order Number: {number}\n"
        f"Customer: {first_name} {last_name}\n"
        f"Status: {status}\n"
        f"City: {city}\n"
        f"Address: {address_text}\n"
        f"Amount: {amount:,.2f} KZT"
    )


async def resolve_delivery_details(
    order: dict[str, Any], supabase: SupabaseClient
) -> tuple[str, str]:
    address = ((order.get("delivery") or {}).get("address") or {})
    city = (address.get("city") or "").strip()
    address_text = (address.get("text") or "").strip()
    if city and address_text:
        return city, address_text

    order_id = order.get("id")
    if not order_id:
        return city or "Unknown", address_text or "-"

    fallback = await supabase.fetch_order_delivery_by_retailcrm_id(int(order_id))
    if fallback:
        city = city or (fallback.get("city") or "").strip()
        address_text = address_text or (fallback.get("address") or "").strip()

    return city or "Unknown", address_text or "-"


async def send_telegram(message: str, settings: TelegramSettings) -> None:
    url = f"https://api.telegram.org/bot{settings.bot_token}/sendMessage"
    payload = {"chat_id": settings.chat_id, "text": message}
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        if not data.get("ok"):
            raise RuntimeError(f"Telegram send failed: {data}")


async def main() -> None:
    retail = RetailCRMClient(RetailCRMSettings.from_env())
    supabase = SupabaseClient(SupabaseSettings.from_env())
    telegram = TelegramSettings.from_env()
    notified = load_notified()
    alerts_sent = 0
    page = 1

    while True:
        data = await retail.list_orders(page=page, limit=100)
        orders = data.get("orders", [])
        if not orders:
            break

        for order in orders:
            order_id = order.get("id")
            if not order_id:
                continue
            total = float(order.get("totalSumm") or 0.0)
            if total <= telegram.alert_threshold:
                continue
            if int(order_id) in notified:
                continue

            city, address_text = await resolve_delivery_details(order, supabase)
            message = build_message(order, city, address_text)
            await send_telegram(message, telegram)
            notified.add(int(order_id))
            alerts_sent += 1
            print(f"Sent alert for order_id={order_id}")

        page += 1
        if page > (data.get("pagination", {}).get("totalPageCount", 1)):
            break

    save_notified(notified)
    print(f"Polling complete. alerts_sent={alerts_sent}")


if __name__ == "__main__":
    asyncio.run(main())
