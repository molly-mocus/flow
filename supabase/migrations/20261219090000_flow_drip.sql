-- One append-only chain per immutable start. Revision 1 also protects legacy imports.
create table public.flow_drip (
  start_seq bigint not null references public.flow_medication(seq),
  version integer not null check(version>0),
  observed_at bigint,
  remaining numeric,
  interrupted boolean not null default false,
  actor text not null default lower(auth.jwt()->>'email'),
  created_at timestamptz not null default now(),
  primary key(start_seq,version),
  check ((observed_at is null and remaining is null) or
    (observed_at is not null and remaining is not null and remaining>=0 and remaining<'Infinity'::numeric))
);
alter table public.flow_drip enable row level security;
revoke all on public.flow_drip from public, anon, authenticated;
grant select,insert(start_seq,version,observed_at,remaining,interrupted) on public.flow_drip to authenticated;
create policy member_read on public.flow_drip for select to authenticated using (
  exists(select 1 from public.fluid_members where email=lower((select auth.jwt())->>'email')));
create policy admin_add on public.flow_drip for insert to authenticated with check (
  exists(select 1 from public.fluid_members where email=lower((select auth.jwt())->>'email') and role='admin'));
create function fluid_private.validate_drip() returns trigger language plpgsql
set search_path='' as $$
begin
  if new.version<>(select coalesce(max(version),0)+1 from public.flow_drip where start_seq=new.start_seq)
    or not exists (
      select from public.flow_medication s join public.flow_medication p on p.seq=s.revision
      where s.seq=new.start_seq and s.slot<>'' and s.outcome='taken' and p.category like 'Truyền · %'
        and not exists(select from public.flow_medication x where x.plan=s.plan and x.day=s.day and x.slot=s.slot and x.seq>s.seq)
        and (new.observed_at is null or
          (new.observed_at>extract(epoch from s.recorded_at)*1000 and new.observed_at<=extract(epoch from now())*1000
           and (new.remaining=0 or new.remaining<split_part(p.dose,' ',1)::numeric)))
    ) then raise exception 'invalid or stale infusion observation'; end if;
  return new;
end$$;
create trigger validate_drip before insert on public.flow_drip for each row execute function fluid_private.validate_drip();
create trigger drip_sync after insert on public.flow_drip for each statement execute function fluid_private.bump_sync_signal();
