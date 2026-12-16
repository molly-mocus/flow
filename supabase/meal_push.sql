-- Apply once after iphone_push.sql. Each device opts in independently.
alter table flow_private.devices add column meals boolean not null default false;
alter table flow_private.tickets add column meal boolean not null default false;

create function public.flow_meal_push(endpoint text, enabled boolean default null)
returns boolean language plpgsql security definer set search_path='' as $$
declare state boolean;
begin
 if not exists(select 1 from public.fluid_members where role='admin' and email=lower(auth.jwt()->>'email')) then raise exception 'Forbidden';end if;
 update flow_private.devices d set meals=coalesce(enabled,d.meals)
 where d.owner_id=auth.uid() and d.sub->>'endpoint'=flow_meal_push.endpoint returning meals into state;
 if not found then raise exception 'Device missing';end if;
 return state;
end $$;
revoke all on function public.flow_meal_push from public,anon;
grant execute on function public.flow_meal_push to authenticated;

create or replace function public.flow_push_job(ticket uuid,setup jsonb default null,results jsonb default null)
returns jsonb language plpgsql security definer set search_path='' as $$
declare ids_to_send uuid[];
begin
 if setup is not null or results is not null then
  delete from flow_private.tickets where token=ticket and claimed and created>now()-interval '2 minutes' returning ids into ids_to_send;
  if not found then return null;end if;
  if setup is not null and ids_to_send is null then
   update flow_private.push_config set pair=setup where pair is null;
  else
   update flow_private.devices d set last_status=r.status from jsonb_to_recordset(results) as r(id uuid,status int)
    where d.id=r.id and d.id=any(ids_to_send);
   delete from flow_private.devices where last_status in (404,410);
  end if;
  return 'true'::jsonb;
 end if;
 update flow_private.tickets set claimed=true where token=ticket and not claimed and created>now()-interval '1 minute' returning ids into ids_to_send;
 if not found then return null;end if;
 if ids_to_send is null then return '{"init":true}'::jsonb;end if;
 return jsonb_build_object('meal',(select meal from flow_private.tickets where token=ticket),'pair',(select pair from flow_private.push_config),'targets',
  coalesce((select jsonb_agg(jsonb_build_object('id',id,'sub',sub)) from flow_private.devices where id=any(ids_to_send)),'[]'::jsonb));
end $$;
revoke all on function public.flow_push_job from public,anon,authenticated;
grant execute on function public.flow_push_job to service_role;

create function flow_private.meal_tick() returns void language plpgsql set search_path='' as $$
declare t uuid; targets uuid[]; local_now timestamp:=date_trunc('minute',now() at time zone 'Asia/Ho_Chi_Minh');
begin
 if not exists(select 1 from public.flow_vitals where id='settings'
   and (payload->'mealTimes') ? to_char(local_now,'HH24:MI')) then return; end if;
 -- A recently logged meal covers the closest scheduled time, including midnight.
 if exists(select 1 from public.fluid_records r
   where payload->>'kind'='meal'
   and left(payload->>'when',16) between to_char(local_now-interval '60 minutes','YYYY-MM-DD"T"HH24:MI')
      and to_char(local_now,'YYYY-MM-DD"T"HH24:MI')
   and (coalesce(payload->>'porridge','0')::numeric>0 or coalesce(payload->>'milk','0')::numeric>0
      or coalesce(payload->>'otherKcal','0')::numeric>0)
   and not exists(select 1 from public.flow_vitals v, jsonb_array_elements_text(v.payload->'mealTimes') timeslot(h),
      generate_series(-1,0) delta(n)
      where v.id='settings' and local_now::date+n+h::time < local_now
      and abs(extract(epoch from (local_now::date+n+h::time-(r.payload->>'when')::timestamp)))
        <= extract(epoch from (local_now-(r.payload->>'when')::timestamp)))
 ) then return;end if;
 select array_agg(d.id) into targets from flow_private.devices d join auth.users u on u.id=d.owner_id
   join public.fluid_members m on m.email=lower(u.email)
   where d.meals and m.role='admin' and u.deleted_at is null;
 if targets is null then return;end if;
 insert into flow_private.tickets(ids,meal) values(targets,true) returning token into t;
 perform net.http_post(url:='https://wqbunsdmvloaeflaeovq.supabase.co/functions/v1/flow-reminder',
   headers:=jsonb_build_object('x-flow-ticket',t),body:='{}'::jsonb,timeout_milliseconds:=20000);
end $$;
revoke all on function flow_private.meal_tick from public,anon,authenticated;
select cron.schedule('flow-iphone-meals','* * * * *',
 'select flow_private.meal_tick() where exists(select 1 from flow_private.devices where meals)');
