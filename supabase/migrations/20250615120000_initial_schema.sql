create extension if not exists "pgcrypto";

create type task_status as enum (
    'discovering',
    'negotiating',
    'awaiting_approval',
    'procuring',
    'executing',
    'verifying',
    'settling',
    'completed',
    'failed'
);

create table public.agents (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    description text,
    capabilities jsonb not null default '[]'::jsonb,
    wallet_evm text,
    wallet_svm text,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.services (
    id uuid primary key default gen_random_uuid(),
    agent_id uuid references public.agents (id) on delete set null,
    name text not null,
    url text not null,
    description text,
    price_usdc numeric(18, 6),
    network text,
    scheme text default 'exact',
    input_schema jsonb,
    output_schema jsonb,
    reputation_score numeric(5, 2),
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.tasks (
    id uuid primary key default gen_random_uuid(),
    status task_status not null default 'discovering',
    intent text not null,
    budget_usdc numeric(18, 6) not null,
    preferred_networks jsonb not null default '[]'::jsonb,
    selected_provider jsonb,
    quote jsonb,
    payment_receipt jsonb,
    output_artifact_uri text,
    verification_report jsonb,
    error text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.task_events (
    id uuid primary key default gen_random_uuid(),
    task_id uuid not null references public.tasks (id) on delete cascade,
    event_type text not null,
    payload jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create table public.contracts (
    id uuid primary key default gen_random_uuid(),
    task_id uuid not null references public.tasks (id) on delete cascade,
    provider_url text not null,
    price_usdc numeric(18, 6) not null,
    network text not null,
    scope jsonb not null default '{}'::jsonb,
    sla jsonb not null default '{}'::jsonb,
    signed_at timestamptz not null default now()
);

create table public.payments (
    id uuid primary key default gen_random_uuid(),
    task_id uuid not null references public.tasks (id) on delete cascade,
    network text not null,
    scheme text not null default 'exact',
    amount_usdc numeric(18, 6) not null,
    asset text,
    pay_to text,
    facilitator_ref text,
    settlement_response jsonb,
    tx_signature text,
    status text not null default 'pending',
    created_at timestamptz not null default now()
);

create table public.transactions (
    id uuid primary key default gen_random_uuid(),
    payment_id uuid references public.payments (id) on delete set null,
    network text not null,
    tx_signature text not null,
    block_time timestamptz,
    metadata jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);

create table public.reputation (
    id uuid primary key default gen_random_uuid(),
    provider_key text not null,
    score numeric(5, 2) not null,
    sample_size integer not null default 0,
    networks jsonb not null default '[]'::jsonb,
    metrics jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now(),
    unique (provider_key)
);

create index idx_tasks_status on public.tasks (status);
create index idx_tasks_created_at on public.tasks (created_at desc);
create index idx_task_events_task_id on public.task_events (task_id, created_at);
create index idx_payments_task_id on public.payments (task_id);
create index idx_services_url on public.services (url);

alter table public.agents enable row level security;
alter table public.services enable row level security;
alter table public.tasks enable row level security;
alter table public.task_events enable row level security;
alter table public.contracts enable row level security;
alter table public.payments enable row level security;
alter table public.transactions enable row level security;
alter table public.reputation enable row level security;

create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create trigger agents_updated_at
    before update on public.agents
    for each row execute function public.set_updated_at();

create trigger services_updated_at
    before update on public.services
    for each row execute function public.set_updated_at();

create trigger tasks_updated_at
    before update on public.tasks
    for each row execute function public.set_updated_at();

create trigger reputation_updated_at
    before update on public.reputation
    for each row execute function public.set_updated_at();
