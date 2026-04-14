from __future__ import annotations

from collections import defaultdict
from datetime import datetime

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
    supabase = SupabaseClient(SupabaseSettings.from_env())
    rows = await supabase.fetch_orders_for_dashboard(days=days)

    buckets: dict[str, dict[str, float]] = defaultdict(
        lambda: {"count": 0, "revenue": 0.0}
    )
    for row in rows:
        created_at = row.get("created_at")
        if not created_at:
            continue
        day_key = datetime.fromisoformat(
            created_at.replace("Z", "+00:00")
        ).strftime("%Y-%m-%d")
        buckets[day_key]["count"] += 1
        buckets[day_key]["revenue"] += float(row.get("total_sum") or 0.0)

    labels = sorted(buckets.keys())
    return {
        "labels": labels,
        "counts": [int(buckets[label]["count"]) for label in labels],
        "revenue": [round(buckets[label]["revenue"], 2) for label in labels],
    }
