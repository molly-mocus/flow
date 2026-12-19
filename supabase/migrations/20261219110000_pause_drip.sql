-- Keep each transition in the existing versioned stream. Only the server sets times.
alter table public.flow_drip
  add column pause_action text check (pause_action in ('pause','resume')),
  add column paused_at bigint,
  add column paused_ms bigint not null default 0,
  add column sample_pause_ms bigint not null default 0,
  add column last_resume bigint;
grant insert(pause_action) on public.flow_drip to authenticated;

create function fluid_private.drip_transition() returns trigger language plpgsql
set search_path='' as $$
declare
  prev public.flow_drip%rowtype;
  stamp bigint:=floor(extract(epoch from now())*1000);
begin
  select * into prev from public.flow_drip where start_seq=new.start_seq and version=new.version-1;
  new.paused_ms:=coalesce(prev.paused_ms,0);
  new.last_resume:=prev.last_resume;
  new.sample_pause_ms:=new.paused_ms;
  if new.pause_action is not null then
    if prev.remaining=0 or new.remaining=0 then raise exception 'infusion finished'; end if;
    if prev.version is not null then
      new.remaining:=prev.remaining;
      new.observed_at:=prev.observed_at;
      new.interrupted:=prev.interrupted;
      new.sample_pause_ms:=prev.sample_pause_ms;
    end if;
    if new.pause_action='pause' then
      if prev.paused_at is not null then raise exception 'already paused'; end if;
      new.paused_at:=stamp;
    else
      if prev.paused_at is null or stamp<prev.paused_at then raise exception 'not paused'; end if;
      new.paused_ms:=new.paused_ms+stamp-prev.paused_at;
      new.last_resume:=stamp;
    end if;
  elsif prev.paused_at is not null then
    if new.remaining is distinct from 0 then raise exception 'resume first'; end if;
    new.paused_ms:=new.paused_ms+greatest(0,new.observed_at-prev.paused_at);
    new.interrupted:=true;
  end if;
  if new.pause_action is null and new.observed_at<new.last_resume then
    raise exception 'observation before latest resume';
  end if;
  return new;
end$$;
create trigger apply_drip_transition before insert on public.flow_drip
  for each row execute function fluid_private.drip_transition();

-- Preserve the rest of the installed phone reminder function.
do $$
declare
  src text:=pg_get_functiondef('flow_private.tick()'::regprocedure);
  anchor text:='cross join lateral (select ceil(extract(epoch from l.recorded_at)/60 +';
begin
  if position(anchor in src)=0 then raise exception 'unexpected reminder function'; end if;
  execute replace(src,anchor,
    'left join lateral (select paused_at,paused_ms,remaining from public.flow_drip where start_seq=l.seq order by version desc limit 1) obs on true
     cross join lateral (select ceil(case when obs.paused_at is not null or obs.remaining=0 then null else extract(epoch from l.recorded_at)/60 + coalesce(obs.paused_ms,0)/60000.0 end +');
end$$;
