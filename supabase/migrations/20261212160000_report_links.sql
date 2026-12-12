-- Only encrypted page snapshots are stored here. The raw access token and
-- decryption key are never persisted in this table.
create table public.flow_report_links (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid(),
  token_hash text not null unique check (token_hash ~ '^[0-9a-f]{64}$'),
  ciphertext text not null check (octet_length(ciphertext) between 40 and 12582912),
  kind text not null check (kind in ('day','range')),
  created_at timestamptz not null default now(),
  hours integer not null check (hours in (1,24,168)),
  expires_at timestamptz not null
);
create index flow_link_expiry on public.flow_report_links(expires_at);
alter table public.flow_report_links enable row level security;
revoke all on public.flow_report_links from public,anon,authenticated;
grant insert(token_hash,ciphertext,kind,hours),select(id,created_at,expires_at,kind),delete on public.flow_report_links to authenticated;
create policy manage_own_reports on public.flow_report_links for all to authenticated
using (owner_id=(select auth.uid()) and exists(select 1 from public.fluid_members m
  where m.email=lower((select auth.jwt())->>'email') and m.role='admin'))
with check (owner_id=(select auth.uid()) and exists(select 1 from public.fluid_members m
  where m.email=lower((select auth.jwt())->>'email') and m.role='admin'));

create function fluid_private.flow_link_expiry() returns trigger
language plpgsql security definer set search_path='' as $$
begin
  new.created_at:=now();
  new.expires_at:=now()+make_interval(hours=>new.hours);
  delete from public.flow_report_links where expires_at<=now();
  return new;
end$$;
revoke all on function fluid_private.flow_link_expiry() from public,anon,authenticated;
create trigger set_link_expiry before insert on public.flow_report_links
for each row execute function fluid_private.flow_link_expiry();

create function public.flow_open_report(access_token text) returns jsonb
language sql stable security definer set search_path='' as $$
  select jsonb_build_object('ciphertext',r.ciphertext,'expires_at',r.expires_at)
  from public.flow_report_links r
  where length(access_token)=64 and r.token_hash=encode(sha256(convert_to(access_token,'UTF8')),'hex')
    and r.expires_at>now()
$$;
revoke all on function public.flow_open_report(text) from public,anon,authenticated;
grant execute on function public.flow_open_report(text) to anon,authenticated;
