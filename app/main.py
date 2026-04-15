from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import PROJECT_ROOT, SupabaseSettings
from app.supabase_client import SupabaseClient

app = FastAPI(title="GBC Analytics Dashboard")
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "app/templates"))


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "dashboard.html", {})


@app.get("/api/orders/daily")
async def orders_daily(days: int = Query(default=30, ge=1, le=365)) -> dict:
    payload = await _build_dashboard_payload(days)
    if "error" in payload:
        return payload
    return {
        "labels": payload["daily"]["labels"],
        "counts": payload["daily"]["counts"],
        "revenue": payload["daily"]["revenue"],
    }


@app.get("/api/dashboard")
async def dashboard_data(days: int = Query(default=30, ge=1, le=365)) -> dict:
    return await _build_dashboard_payload(days)


def _parse_created_at(value: str) -> datetime:
    if value.endswith("Z"):
        value = value.replace("Z", "+00:00")
    return datetime.fromisoformat(value)


async def _build_dashboard_payload(days: int) -> dict[str, Any]:
    supabase = SupabaseClient(SupabaseSettings.from_env())
    try:
        rows = await supabase.fetch_orders_for_dashboard(days=days)
    except Exception as exc:  # noqa: BLE001
        return {"error": f"Failed to fetch dashboard data: {exc}"}

    buckets: dict[str, dict[str, float]] = defaultdict(
        lambda: {"count": 0, "revenue": 0.0}
    )
    city_buckets: dict[str, dict[str, float]] = defaultdict(
        lambda: {"count": 0, "revenue": 0.0}
    )
    status_counts: dict[str, int] = defaultdict(int)
    top_orders: list[dict[str, Any]] = []
    deliveries: list[dict[str, Any]] = []

    total_orders = 0
    total_revenue = 0.0
    for row in rows:
        created_at = row.get("created_at")
        if not created_at:
            continue
        day_key = _parse_created_at(created_at).strftime("%Y-%m-%d")
        city = (row.get("city") or "").strip()
        address = (row.get("address") or "").strip()
        status = (row.get("status") or "Unknown").strip() or "Unknown"
        order_revenue = float(row.get("total_sum") or 0.0)
        city_label = city or "Unknown"

        buckets[day_key]["count"] += 1
        buckets[day_key]["revenue"] += order_revenue
        city_buckets[city_label]["count"] += 1
        city_buckets[city_label]["revenue"] += order_revenue
        status_counts[status] += 1

        total_orders += 1
        total_revenue += order_revenue
        top_orders.append(
            {
                "order_number": row.get("order_number") or row.get("retailcrm_order_id"),
                "city": city,
                "status": status,
                "total_sum": round(order_revenue, 2),
                "created_at": day_key,
            }
        )
        if city or address:
            deliveries.append(
                {
                    "order_number": row.get("order_number")
                    or row.get("retailcrm_order_id"),
                    "city": city,
                    "address": address,
                    "status": status,
                    "total_sum": round(order_revenue, 2),
                    "created_at": day_key,
                }
            )

    labels = sorted(buckets.keys())
    avg_order_value = round(total_revenue / total_orders, 2) if total_orders else 0.0

    sorted_cities = sorted(
        city_buckets.items(),
        key=lambda item: item[1]["revenue"],
        reverse=True,
    )
    sorted_statuses = sorted(
        status_counts.items(),
        key=lambda item: item[1],
        reverse=True,
    )
    top_orders_sorted = sorted(
        top_orders, key=lambda item: item["total_sum"], reverse=True
    )[:10]
    deliveries_sorted = sorted(
        deliveries,
        key=lambda item: (item["created_at"], str(item["order_number"] or "")),
        reverse=True,
    )[:10]

    return {
        "kpis": {
            "total_orders": total_orders,
            "total_revenue": round(total_revenue, 2),
            "average_order_value": avg_order_value,
            "active_days": len(labels),
        },
        "daily": {
            "labels": labels,
            "counts": [int(buckets[label]["count"]) for label in labels],
            "revenue": [round(buckets[label]["revenue"], 2) for label in labels],
        },
        "cities": {
            "labels": [name for name, _ in sorted_cities][:10],
            "counts": [int(meta["count"]) for _, meta in sorted_cities][:10],
            "revenue": [round(meta["revenue"], 2) for _, meta in sorted_cities][:10],
        },
        "statuses": {
            "labels": [name for name, _ in sorted_statuses],
            "counts": [int(count) for _, count in sorted_statuses],
        },
        "top_orders": top_orders_sorted,
        "deliveries": deliveries_sorted,
    }
