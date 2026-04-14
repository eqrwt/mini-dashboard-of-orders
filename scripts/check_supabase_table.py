from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


async def main() -> int:
    load_dotenv(ROOT / ".env")
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        print("ERROR: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in .env")
        return 1

    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            f"{url}/rest/v1/orders?select=id&limit=1",
            headers=headers,
        )

    if response.status_code == 404:
        print(
            "ERROR: REST returned 404 for orders. Apply sql/schema.sql in Supabase SQL editor."
        )
        return 1
    if response.status_code != 200:
        print(f"ERROR: Supabase check failed ({response.status_code}): {response.text[:500]}")
        return 1

    print("OK: Supabase table public.orders is reachable via REST.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
