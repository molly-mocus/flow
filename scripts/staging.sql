-- Run only against a fresh disposable PostgreSQL database.
create role anon;
create role authenticated;
create schema auth;
create schema fluid_private;
create function auth.uid() returns uuid language sql as $$select '10000000-0000-4000-8000-000000000001'::uuid$$;
create function auth.jwt() returns jsonb language sql as $$select jsonb_build_object('email',current_setting('app.email'))$$;
grant usage on schema auth to authenticated;
create table public.fluid_members(email text primary key,role text);
insert into public.fluid_members values ('admin@test.invalid','admin'),('viewer@test.invalid','viewer');
grant select on public.fluid_members to authenticated;
create function public.fluid_stamp_record() returns trigger language plpgsql as $$begin new.updated_at=now();new.updated_by=auth.uid();return new;end$$;
create function fluid_private.log_change() returns trigger language plpgsql as $$begin return null;end$$;
create function fluid_private.bump_sync_signal() returns trigger language plpgsql as $$begin return null;end$$;

-- Minimal objects normally installed by iphone_push.sql and meal_push.sql.
create schema flow_private;
create table flow_private.tickets(token uuid primary key default gen_random_uuid(), ids uuid[], created timestamptz default now(), claimed boolean default false, meal boolean default false);
create table flow_private.devices(id uuid primary key default gen_random_uuid(), owner_id uuid, sub jsonb, last_status int, meals boolean default false, unique(owner_id,sub));
create table flow_private.push_config(pair jsonb);
