-- Idempotency keys for spend-initiating POSTs (e.g. task creation).
-- A repeated request with the same Idempotency-Key returns the original task
-- instead of starting a new paid pipeline.

create table public.idempotency_keys (
    key text primary key,
    task_id uuid not null references public.tasks (id) on delete cascade,
    created_at timestamptz not null default now()
);

alter table public.idempotency_keys enable row level security;
