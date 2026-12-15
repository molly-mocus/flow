-- Append only. A dose references the immutable schedule revision in effect.
create table public.flow_medication (
  seq bigint generated always as identity primary key,
  plan uuid not null,
  day date not null,
  slot text not null default '',
  previous bigint,
  revision bigint,
  name text, dose text, times text[], until_day date,
  enabled boolean, remind boolean,
  outcome text, actual time, reason text,
  actor text not null default lower(auth.jwt()->>'email'),
  recorded_at timestamptz not null default now(),
  unique(plan,slot,day,previous)
);
create index flow_medication_history on public.flow_medication(plan,slot,day desc,seq desc);
alter table public.flow_medication enable row level security;
revoke all on public.flow_medication from public,anon,authenticated;
grant select,insert(plan,day,slot,previous,revision,name,dose,times,until_day,enabled,remind,outcome,actual,reason)
 on public.flow_medication to authenticated;
create policy member_read on public.flow_medication for select to authenticated using (
 exists(select 1 from public.fluid_members where email=lower((select auth.jwt())->>'email')));
create policy admin_add on public.flow_medication for insert to authenticated with check (
 exists(select 1 from public.fluid_members where email=lower((select auth.jwt())->>'email') and role='admin'));

create function fluid_private.check_medication() returns trigger language plpgsql
set search_path = pg_catalog, public as $$
declare
  p public.flow_medication;
  last_seq bigint;
  clock_vn timestamp := now() at time zone 'Asia/Ho_Chi_Minh';
begin
  perform pg_advisory_xact_lock(hashtextextended(new.plan::text,0));
  select * into p from public.flow_medication
    where plan=new.plan and slot='' and (new.slot='' or day<=new.day)
    order by day desc,seq desc limit 1;
  if new.slot='' then
    if new.previous is distinct from p.seq or new.day<clock_vn::date or new.day<p.day
      or exists(select from public.flow_medication where plan=new.plan and slot<>'' and day>=new.day)
      or coalesce(length(trim(new.name)),0) not between 1 and 100
      or length(new.dose)>100 or new.enabled is null or new.remind is null
      or coalesce(cardinality(new.times),0) not between 1 and 12
      or (select count(distinct t) from unnest(new.times) t where t ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$')<>cardinality(new.times)
      or new.until_day<new.day or new.revision is not null or new.outcome is not null or new.actual is not null
    then raise exception 'invalid or stale plan'; end if;
  else
    select seq into last_seq from public.flow_medication where plan=new.plan and day=new.day and slot=new.slot order by seq desc limit 1;
    if p.seq is null or new.revision is distinct from p.seq or not p.enabled or p.until_day<new.day
      or not(new.slot=any(p.times)) or new.previous is distinct from last_seq
      or new.day>clock_vn::date or new.outcome is null or new.outcome not in ('taken','skip','undo')
      or (new.outcome='taken')<>(new.actual is not null) or new.day+new.actual>clock_vn
      or (new.outcome='skip' and coalesce(length(trim(new.reason)),0)=0)
      or (new.outcome='undo' and last_seq is null) or length(new.reason)>300
    then raise exception 'invalid or stale dose'; end if;
  end if;
  return new;
end$$;
create trigger check_medication before insert on public.flow_medication
 for each row execute function fluid_private.check_medication();
create trigger medication_sync after insert on public.flow_medication
 for each statement execute function fluid_private.bump_sync_signal();
