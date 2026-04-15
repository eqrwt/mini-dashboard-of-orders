# GBC Analytics Dashboard (Python)

Implementation for the test assignment:
- Import 50 test orders to RetailCRM
- Sync RetailCRM orders to Supabase
- Show dashboard chart from Supabase data
- Send Telegram alerts for orders above 50,000 KZT

## 1) Setup accounts

Create free accounts/services:
- RetailCRM demo account
- Supabase project
- Vercel account
- Telegram bot via BotFather

## 2) Project setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Put secrets in the **project root** (same directory as `mock_orders.json`):

- **Preferred:** `.env` (gitignored). Copy from `.env.example` and fill in real values: `cp .env.example .env`
- **Also supported:** if you only have `.env.example`, the app loads it when `.env` is missing. Do **not** commit real API keys in `.env.example` if the repo is public—use placeholders there and real values only in `.env`.

`SUPABASE_URL` must be your project URL (`https://<ref>.supabase.co`). `SUPABASE_SERVICE_ROLE_KEY` must be the **service_role** JWT from Supabase (long string starting with `eyJ...`), not the project URL.

Validate configuration (does not print secret values):

```bash
python scripts/verify_env.py
python scripts/check_supabase_table.py
```

Or run upload + sync in one go (stops on first error):

```bash
python scripts/run_pipeline.py
```

Fill `.env`:
- `RETAILCRM_BASE_URL`
- `RETAILCRM_API_KEY`
- `RETAILCRM_SITE` (default `store`)
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `ALERT_THRESHOLD` (default `50000`)

## 3) Create Supabase schema

Run SQL from `sql/schema.sql` in Supabase SQL editor. The schema includes an `address` column used by the dashboard delivery table.

If `public.orders` already exists, run this migration before syncing again:

```sql
alter table public.orders add column if not exists address text;
```

Then confirm `public.orders` exists (Table Editor) or run `python scripts/check_supabase_table.py`.
Note: `scripts/check_supabase_table.py` only verifies that `public.orders` is reachable through Supabase REST; it does not validate column completeness.

## 4) Import mock orders into RetailCRM

`mock_orders.json` is included in this repository.

```bash
python scripts/upload_to_retailcrm.py
```

This import preserves `delivery.address.city` and `delivery.address.text` from `mock_orders.json` so the dashboard can show city and address details after sync.

## 5) Sync RetailCRM -> Supabase

```bash
python scripts/sync_retailcrm_to_supabase.py
```

If you previously imported orders without delivery info, re-import the mock orders and run sync again so Supabase receives populated `city` and `address` fields.

## 6) Run dashboard locally

```bash
uvicorn app.main:app --reload
```

Open: `http://127.0.0.1:8000`

The dashboard reads city names exactly as stored in RetailCRM/Supabase and includes a separate delivery details table with full addresses.

## 7) Telegram notifications for high-value orders

This script polls RetailCRM and sends one-time alerts for orders above threshold.
Sent order IDs are stored in `data/notified_orders.json`.

```bash
python scripts/poll_and_notify.py
```

## 8) Push to GitHub (first time)

From the project root (this repo is already initialized with `main`):

```bash
git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git
git push -u origin main
```

## 9) Deploy to Vercel

1. Push this project to GitHub.
2. Import the repository in Vercel.
3. Add the same environment variables from `.env`.
4. Deploy.

`vercel.json` is configured for FastAPI Python runtime.

## Submission artifacts

After deployment and live checks, update this section:
- Dashboard URL (Vercel): `TODO` — set in Vercel project after deploy (`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` only).
- GitHub repo URL: `TODO` — create a public repo, `git remote add origin ...`, push `main`.
- Telegram screenshot path/link: `TODO` — run `python scripts/poll_and_notify.py` after RetailCRM has orders above the threshold, then screenshot the chat.

Hand off to the reviewer (per assignment): message **@DmitriyKrasnikov** on Telegram with links + screenshot.

## AI prompts, blockers, and fixes

### Prompts used
1. "Build a Python implementation for this test assignment with RetailCRM, Supabase, dashboard and Telegram alerting."
2. "Make scripts idempotent and production-safe enough for demo usage."
3. "Prepare deployment-ready README and Vercel config."

### Where I got stuck
- RetailCRM payload shape can vary by account/site settings.
- RetailCRM/Supabase field mappings required careful normalization.
- Vercel Python routing for FastAPI needs explicit `vercel.json`.

### How I solved it
- Added dedicated mapping functions and centralized API wrappers.
- Used Supabase upsert with conflict key (`retailcrm_order_id`) to avoid duplicates.
- Kept dashboard simple and data-driven via `/api/orders/daily`.
