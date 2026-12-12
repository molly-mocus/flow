-- Separate from fluid_records so older clients never count vital signs as fluid.
create table public.flow_vitals (
  id text primary key,
  payload jsonb not null,
  updated_at timestamptz not null default now(),
  updated_by uuid not null default auth.uid(),
  check (jsonb_typeof(payload) = 'object' and payload ? 'id' and payload->>'id' = id),
  check (id = 'settings' or (
    id ~ '^[0-9a-f-]{36}$' and payload ?& array['when','slot','sys','dia','pulse']
    and payload->>'slot' in ('am','pm','extra')
    and (payload->>'sys')::integer > (payload->>'dia')::integer
    and (payload->>'dia')::integer > 0 and (payload->>'pulse')::integer > 0
  ))
);
alter table public.flow_vitals enable row level security;
revoke all on public.flow_vitals from public, anon, authenticated;
grant select,insert,update,delete on public.flow_vitals to authenticated;
create policy member_read on public.flow_vitals for select to authenticated
using (exists (select 1 from public.fluid_members m where m.email=lower((select auth.jwt())->>'email')));
create policy admin_write on public.flow_vitals for all to authenticated
using (exists (select 1 from public.fluid_members m where m.email=lower((select auth.jwt())->>'email') and m.role='admin'))
with check (updated_by=(select auth.uid()) and exists (select 1 from public.fluid_members m where m.email=lower((select auth.jwt())->>'email') and m.role='admin'));
create trigger flow_stamp before insert or update on public.flow_vitals
for each row execute function public.fluid_stamp_record();
create trigger flow_audit after insert or update or delete on public.flow_vitals
for each row execute function fluid_private.log_change();
create trigger flow_sync after insert or update or delete on public.flow_vitals
for each statement execute function fluid_private.bump_sync_signal();
