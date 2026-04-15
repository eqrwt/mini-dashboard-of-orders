# GBC Analytics Dashboard

Python implementation of the test assignment:
- import 50 test orders into RetailCRM
- sync RetailCRM orders into Supabase
- show analytics in a dashboard
- send Telegram alerts for orders above `50,000` KZT

## What is in this repo

- [app/main.py](/Users/alimanbibolov/query_dashboard/app/main.py): FastAPI app for the dashboard API and HTML page
- [app/templates/dashboard.html](/Users/alimanbibolov/query_dashboard/app/templates/dashboard.html): dashboard UI
- [scripts/upload_to_retailcrm.py](/Users/alimanbibolov/query_dashboard/scripts/upload_to_retailcrm.py): imports mock orders into RetailCRM
- [scripts/sync_retailcrm_to_supabase.py](/Users/alimanbibolov/query_dashboard/scripts/sync_retailcrm_to_supabase.py): syncs RetailCRM orders to Supabase
- [scripts/poll_and_notify.py](/Users/alimanbibolov/query_dashboard/scripts/poll_and_notify.py): polls RetailCRM and sends Telegram alerts
- [scripts/backfill_delivery_from_mock.py](/Users/alimanbibolov/query_dashboard/scripts/backfill_delivery_from_mock.py): repairs missing `city` and `address` in Supabase from `mock_orders.json`
- [scripts/repair_retailcrm_delivery_from_mock.py](/Users/alimanbibolov/query_dashboard/scripts/repair_retailcrm_delivery_from_mock.py): repairs missing `delivery.address` in old RetailCRM orders
- [sql/schema.sql](/Users/alimanbibolov/query_dashboard/sql/schema.sql): Supabase schema

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill `.env` in the project root:

- `RETAILCRM_BASE_URL`
- `RETAILCRM_API_KEY`
- `RETAILCRM_SITE` default: `store`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `ALERT_THRESHOLD` default: `50000`

Validate config:

```bash
python scripts/verify_env.py
python scripts/check_supabase_table.py
```

## Supabase schema

Run [sql/schema.sql](/Users/alimanbibolov/query_dashboard/sql/schema.sql) in Supabase SQL editor.

The final schema stores:
- order identifiers
- status
- total amount
- customer fields
- `city`
- `address`
- full `raw_payload`

If `public.orders` already exists, run:

```sql
alter table public.orders add column if not exists address text;
```

`scripts/check_supabase_table.py` only checks that the table is reachable through Supabase REST. It does not validate all columns.

## Normal data flow

### 1. Import mock orders to RetailCRM

```bash
python -m scripts.upload_to_retailcrm
```

Important: the final import version preserves:
- `delivery.address.city`
- `delivery.address.text`

That is required for correct dashboard data and Telegram messages.

### 2. Sync RetailCRM to Supabase

```bash
python -m scripts.sync_retailcrm_to_supabase
```

This script syncs all orders currently present in RetailCRM, not only the latest imported batch.

### 3. Run dashboard locally

```bash
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000)

Dashboard includes:
- KPI cards
- daily orders and revenue chart
- status breakdown
- top cities by revenue
- top orders
- recent delivery details with city and address

### 4. Run Telegram alerts

```bash
python -m scripts.poll_and_notify
```

This script:
- polls RetailCRM
- sends one-time alerts for orders above the threshold
- stores sent IDs in `data/notified_orders.json`

Final Telegram message includes:
- order ID
- order number
- customer name
- status
- city
- address
- amount

## RetailCRM / Supabase bug fixes

This project had two important data bugs.

### Bug 1. New orders were created without city and address

Problem:
- `mock_orders.json` contained delivery data
- early `upload_to_retailcrm.py` versions did not send the `delivery` block to RetailCRM
- because of that, RetailCRM stored orders without `delivery.address.city` and `delivery.address.text`
- sync then copied `NULL` values into Supabase

Fix:
- updated [scripts/upload_to_retailcrm.py](/Users/alimanbibolov/query_dashboard/scripts/upload_to_retailcrm.py) to preserve `delivery`
- updated [scripts/sync_retailcrm_to_supabase.py](/Users/alimanbibolov/query_dashboard/scripts/sync_retailcrm_to_supabase.py) to map both `city` and `address`
- updated [sql/schema.sql](/Users/alimanbibolov/query_dashboard/sql/schema.sql) to add `address`
- updated dashboard API and UI to show delivery details

### Bug 2. Old orders already stored in RetailCRM still had missing delivery data

Problem:
- after the import fix, only new RetailCRM orders had correct city/address
- older orders, created before the fix, still had no delivery data in RetailCRM itself
- those old orders appeared as `NULL` in Supabase and as `Unknown` / `-` in Telegram

Fix:
- added [scripts/backfill_delivery_from_mock.py](/Users/alimanbibolov/query_dashboard/scripts/backfill_delivery_from_mock.py) to repair missing `city` and `address` in Supabase for old rows
- added [scripts/repair_retailcrm_delivery_from_mock.py](/Users/alimanbibolov/query_dashboard/scripts/repair_retailcrm_delivery_from_mock.py) to repair old RetailCRM orders directly by matching them back to `mock_orders.json`
- added RetailCRM order edit support in [app/retailcrm.py](/Users/alimanbibolov/query_dashboard/app/retailcrm.py)
- updated [scripts/poll_and_notify.py](/Users/alimanbibolov/query_dashboard/scripts/poll_and_notify.py) so Telegram can fall back to Supabase delivery data when older RetailCRM rows are incomplete

## Repair existing bad data

If you already imported orders with missing `city` and `address`, use this sequence.

### Repair old RetailCRM orders

```bash
python -m scripts.repair_retailcrm_delivery_from_mock
```

This updates old RetailCRM orders that were created before the import fix.

### Re-sync repaired orders to Supabase

```bash
python -m scripts.sync_retailcrm_to_supabase
```

### Optional: backfill Supabase rows from mock file

```bash
python -m scripts.backfill_delivery_from_mock
```

This is useful if Supabase still has old rows with missing location fields and you want to repair them without deleting data.

## Deployment to Vercel

This repo already includes [vercel.json](/Users/alimanbibolov/query_dashboard/vercel.json) for the FastAPI runtime.

### Push to GitHub

```bash
git add .
git commit -m "Final submission"
git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git
git push -u origin main
```

### Deploy

1. Import the GitHub repository into Vercel
2. Add environment variables:

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

3. Deploy

For the dashboard itself, Supabase variables are required. RetailCRM and Telegram variables are only needed when running scripts that talk to those services.

## Submission checklist

- RetailCRM contains imported mock orders
- Supabase contains synced orders with `city` and `address`
- dashboard loads and shows analytics
- Telegram alert works for orders above `50,000` KZT
- Vercel deployment is live
- README documents the build process and bug fixes

## AI prompts, blockers, and fixes

### Prompts used with Claude Code / Codex
1. "Build a Python implementation for this test assignment with RetailCRM, Supabase, dashboard and Telegram alerting."
2. "Fix the dashboard so it shows city names, status breakdown, top orders, and delivery details."
3. "Investigate why Supabase stores NULL in city and address even though mock orders contain delivery data."
4. "Repair old orders without deleting them from Supabase."
5. "Repair old RetailCRM orders so Telegram alerts also show the correct city and address."
6. "Prepare deployment-ready instructions for GitHub and Vercel."

### Where I got stuck
- RetailCRM accepted order creation, but early payloads were missing `delivery`
- Supabase originally had no `address` column
- old orders in RetailCRM remained incomplete even after the import bug was fixed
- Telegram alerts read from RetailCRM, so old repaired Supabase data alone was not enough
- syncing all RetailCRM orders caused a larger row count than the latest imported batch

### How I solved it
- preserved `delivery.address.city` and `delivery.address.text` on import
- expanded Supabase schema and sync mapping with `address`
- extended the dashboard to display delivery data clearly
- added a Supabase backfill script for old synced rows
- added a RetailCRM repair script for old orders missing delivery data
- added Telegram fallback to Supabase delivery fields for older orders
- kept sync idempotent by upserting on `retailcrm_order_id`

## Recent implementation history

Relevant commits in this repo:
- `943a0f8` initial implementation
- `63dee22` fixed RetailCRM import request format
- `abefdba` improved dashboard
- `b717959` fixed city/address dashboard bug
- `cecd833` added old-order repair flow
- `7db0d14` verified Telegram API
- `ae5623c` fixed old RetailCRM orders with missing address/city
