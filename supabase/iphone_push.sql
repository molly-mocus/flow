-- Supabase only. Run after deploying the flow-reminder function.
create extension if not exists pg_cron;
create extension if not exists pg_net;
create schema if not exists flow_private;
revoke all on schema flow_private from public,anon,authenticated;
create table flow_private.push_config(singleton boolean primary key default true check(singleton),pair jsonb);
insert into flow_private.push_config default values;
create table flow_private.devices(
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users on delete cascade,
 sub jsonb not null, last_status int, unique(owner_id,sub));
create table flow_private.tickets(
 token uuid primary key default gen_random_uuid(),created timestamptz default now(),
 ids uuid[],claimed boolean default false);
create function public.flow_push_device(subscription jsonb default null,remove_device boolean default false)
returns text language plpgsql security definer set search_path='' as $$
declare pub text;
begin
 if not exists(select 1 from public.fluid_members where role='admin' and email=lower(auth.jwt()->>'email')) or auth.uid() is null then raise exception 'Forbidden';end if;
 select pair->>'publicKey' into pub from flow_private.push_config;
 if subscription is null then return pub;end if;
 if remove_device then
   delete from flow_private.devices where owner_id=auth.uid() and sub->>'endpoint'=subscription->>'endpoint';
   return pub;
 end if;
 if pub is null or length(subscription::text)>1500 or
 coalesce(subscription->>'endpoint','') !~ '^https://web[.]push[.]apple[.]com/[A-Za-z0-9_=-]+$' or
 coalesce(subscription#>>'{keys,p256dh}','') !~ '^[A-Za-z0-9_-]{87}$' or
 coalesce(subscription#>>'{keys,auth}','') !~ '^[A-Za-z0-9_-]{22}$' then raise exception 'Invalid subscription';end if;
 delete from flow_private.devices where owner_id=auth.uid() and sub->>'endpoint'=subscription->>'endpoint';
 if (select count(*) from flow_private.devices where owner_id=auth.uid())>=20 then raise exception 'Device limit';end if;
 insert into flow_private.devices(owner_id,sub) values(auth.uid(),subscription);
 return pub;
end $$;
revoke all on function public.flow_push_device from public,anon;
grant execute on function public.flow_push_device to authenticated;

create function public.flow_push_job(ticket uuid,setup jsonb default null,results jsonb default null)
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
 return jsonb_build_object('pair',(select pair from flow_private.push_config),'targets',
  coalesce((select jsonb_agg(jsonb_build_object('id',id,'sub',sub)) from flow_private.devices where id=any(ids_to_send)),'[]'::jsonb));
end $$;
revoke all on function public.flow_push_job from public,anon,authenticated;
grant execute on function public.flow_push_job to service_role;

create function flow_private.tick() returns void language plpgsql set search_path='' as $$
declare t uuid; targets uuid[]; local_now timestamp:=date_trunc('minute',now() at time zone 'Asia/Ho_Chi_Minh');
begin
 delete from flow_private.tickets where created<now()-interval '2 minutes';
 if exists(select 1 from flow_private.push_config where pair is not null) then
  select array_agg(d.id) into targets from flow_private.devices d join auth.users u on u.id=d.owner_id
   join public.fluid_members m on m.email=lower(u.email) where m.role='admin' and u.deleted_at is null;
  if targets is null then return;end if;
  if not exists(
    select 1 from (values(0),(15),(30)) as delay(minutes)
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
  ) then return;end if;
 end if;
 insert into flow_private.tickets(ids) values(targets) returning token into t;
 perform net.http_post(url:='https://wqbunsdmvloaeflaeovq.supabase.co/functions/v1/flow-reminder',
   headers:=jsonb_build_object('x-flow-ticket',t),body:='{}'::jsonb,timeout_milliseconds:=20000);
end $$;
revoke all on function flow_private.tick from public,anon,authenticated;
select flow_private.tick();
