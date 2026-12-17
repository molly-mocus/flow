create table public.flow_glucose (
  id text primary key,
  payload jsonb not null,
  updated_at timestamptz not null default now(),
  updated_by uuid not null default auth.uid(),
  check (jsonb_typeof(payload) = 'object' and payload ? 'id' and payload->>'id' = id),
  check (id ~ '^[0-9a-f-]{36}$' and payload ?& array['when','value','unit','context','note']
    and jsonb_typeof(payload->'value')='number' and (payload->>'value')::numeric between 0.01 and 9999.99
    and (payload->>'value')::numeric=round((payload->>'value')::numeric,2)
    and coalesce(payload->>'unit','') in ('mmol/L','mg/dL')
    and coalesce(payload->>'context','') in ('Bất kỳ','Lúc đói','Trước ăn','Sau ăn 1 giờ','Sau ăn 2 giờ','Trước ngủ')
    and jsonb_typeof(payload->'note')='string' and length(payload->>'note')<=500
    and coalesce(payload->>'when','') ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}$'
    and to_char((payload->>'when')::timestamp,'YYYY-MM-DD"T"HH24:MI')=payload->>'when')
);
alter table public.flow_glucose enable row level security;
revoke all on public.flow_glucose from public, anon, authenticated;
grant select,insert,update,delete on public.flow_glucose to authenticated;
create policy member_read on public.flow_glucose for select to authenticated
using (exists (select 1 from public.fluid_members m where m.email=lower((select auth.jwt())->>'email')));
create policy admin_write on public.flow_glucose for all to authenticated
using (exists (select 1 from public.fluid_members m where m.email=lower((select auth.jwt())->>'email') and m.role='admin'))
with check (updated_by=(select auth.uid()) and exists (select 1 from public.fluid_members m where m.email=lower((select auth.jwt())->>'email') and m.role='admin'));
create trigger flow_stamp before insert or update on public.flow_glucose
for each row execute function public.fluid_stamp_record();
create trigger flow_audit after insert or update or delete on public.flow_glucose
for each row execute function fluid_private.log_change();
create trigger flow_sync after insert or update or delete on public.flow_glucose
for each statement execute function fluid_private.bump_sync_signal();
