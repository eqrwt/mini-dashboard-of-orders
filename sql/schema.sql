create table if not exists public.orders (
  id bigint generated always as identity primary key,
  retailcrm_order_id bigint not null unique,
  order_number text,
  status text,
  total_sum numeric(12,2) default 0,
  created_at timestamptz,
  first_name text,
  last_name text,
  phone text,
  email text,
  city text,
  address text,
  raw_payload jsonb not null default '{}'::jsonb,
  synced_at timestamptz not null default now()
);

alter table public.orders add column if not exists address text;

create index if not exists idx_orders_created_at on public.orders (created_at);
create index if not exists idx_orders_total_sum on public.orders (total_sum);
