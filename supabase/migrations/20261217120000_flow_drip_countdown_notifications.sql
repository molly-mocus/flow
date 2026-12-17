alter table flow_private.tickets add column notice jsonb;
CREATE OR REPLACE FUNCTION public.flow_push_job(ticket uuid, setup jsonb DEFAULT NULL::jsonb, results jsonb DEFAULT NULL::jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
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
 return jsonb_build_object('notice',(select notice from flow_private.tickets where token=ticket),'meal',(select meal from flow_private.tickets where token=ticket),'pair',(select pair from flow_private.push_config),'targets',
  coalesce((select jsonb_agg(jsonb_build_object('id',id,'sub',sub)) from flow_private.devices where id=any(ids_to_send)),'[]'::jsonb));
end $function$
;
CREATE OR REPLACE FUNCTION flow_private.tick()
 RETURNS void
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
declare msg text; finish_msg text; t uuid; targets uuid[]; local_now timestamp:=date_trunc('minute',now() at time zone 'Asia/Ho_Chi_Minh');
begin
 delete from flow_private.tickets where created<now()-interval '2 minutes';
 if exists(select 1 from flow_private.push_config where pair is not null) then
  select array_agg(d.id) into targets from flow_private.devices d join auth.users u on u.id=d.owner_id
   join public.fluid_members m on m.email=lower(u.email) where m.role='admin' and u.deleted_at is null;
  if targets is null then return;end if;
  select string_agg(to_char(due,'HH24:MI')||' · '||p.name||coalesce(' · '||p.dose,''), E'\n' order by due,p.seq)
    into msg from (values(0),(15),(30)) as delay(minutes)
    cross join lateral (select local_now-delay.minutes*interval '1 minute' as due) s
    cross join lateral (select distinct on(plan) * from public.flow_medication
      where slot='' and day<=due::date order by plan,seq desc) p
    where p.enabled and p.remind and (p.until_day is null or p.until_day>=due::date)
      and to_char(due,'HH24:MI')=any(p.times)
      and coalesce((select outcome from public.flow_medication l where l.plan=p.plan and l.day=due::date
        and l.slot=to_char(due,'HH24:MI') order by seq desc limit 1),'undo')='undo'
      and not exists(select 1 from public.fluid_records where payload->>'kind'='iv'
        and payload#>>'{infusion,plan}'=p.plan::text and payload#>>'{infusion,day}'=due::date::text
        and payload#>>'{infusion,slot}'=to_char(due,'HH24:MI'))
  ;
  select string_agg(p.drug||' · '||p.dose||' · dự kiến hết '||
    to_char(to_timestamp(eta*60) at time zone 'Asia/Ho_Chi_Minh','HH24:MI'), E'\n' order by l.seq)
  into finish_msg
  from public.flow_medication l
  join public.flow_medication p on p.seq=l.revision and p.plan=l.plan
  cross join lateral (select ceil(extract(epoch from l.recorded_at)/60 +
      case when p.drip_rate>0 then split_part(p.dose,' ',1)::numeric*p.drop_factor/p.drip_rate end) eta) timing
  where l.outcome='taken' and p.drip_rate is not null
    and eta-floor(extract(epoch from now())/60) in (10,5,0)
    and not exists(select 1 from public.flow_medication x where x.plan=l.plan and x.day=l.day and x.slot=l.slot and x.seq>l.seq)
    and not exists(select 1 from public.fluid_records where payload->>'kind'='iv' and payload#>>'{infusion,plan}'=p.plan::text
      and payload#>>'{infusion,day}'=l.day::text and payload#>>'{infusion,slot}'=l.slot);
  if finish_msg is not null then
    insert into flow_private.tickets(ids,notice) values(targets,jsonb_build_object('kind','finish','body',
      left(to_char(local_now,'HH24:MI')||' · Kiểm tra túi truyền.'||E'\n'||finish_msg,700))) returning token into t;
    perform net.http_post(url:='https://wqbunsdmvloaeflaeovq.supabase.co/functions/v1/flow-reminder',
      headers:=jsonb_build_object('x-flow-ticket',t),body:='{}'::jsonb,timeout_milliseconds:=20000);
  end if;
  if msg is null then return;end if;
 end if;
 insert into flow_private.tickets(ids,notice) values(targets,jsonb_build_object('kind','rx','body',left('Chưa xác nhận · '||msg,700))) returning token into t;
 perform net.http_post(url:='https://wqbunsdmvloaeflaeovq.supabase.co/functions/v1/flow-reminder',
   headers:=jsonb_build_object('x-flow-ticket',t),body:='{}'::jsonb,timeout_milliseconds:=20000);
end $function$
;
CREATE OR REPLACE FUNCTION flow_private.meal_tick()
 RETURNS void
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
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
 insert into flow_private.tickets(ids,meal,notice) values(targets,true,jsonb_build_object('kind','meal','body','Đến cữ ăn '||to_char(local_now,'HH24:MI')||'. Kiểm tra và ghi lượng thực dùng.')) returning token into t;
 perform net.http_post(url:='https://wqbunsdmvloaeflaeovq.supabase.co/functions/v1/flow-reminder',
   headers:=jsonb_build_object('x-flow-ticket',t),body:='{}'::jsonb,timeout_milliseconds:=20000);
end $function$
;
