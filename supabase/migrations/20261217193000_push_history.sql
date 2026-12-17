create or replace function public.flow_push_device(subscription jsonb default null,remove_device boolean default false)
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
 coalesce(subscription->>'endpoint','') !~ '^https://(web[.]push[.]apple[.]com/[A-Za-z0-9_=-]+|fcm[.]googleapis[.]com/(fcm/send|wp)/[A-Za-z0-9_:=+-]+)$' or
 coalesce(subscription#>>'{keys,p256dh}','') !~ '^[A-Za-z0-9_-]{87}$' or
 coalesce(subscription#>>'{keys,auth}','') !~ '^[A-Za-z0-9_-]{22}$' then raise exception 'Invalid subscription';end if;
 update flow_private.devices set sub=subscription where owner_id=auth.uid() and sub->>'endpoint'=subscription->>'endpoint';
 if found then return pub;end if;
 if (select count(*) from flow_private.devices where owner_id=auth.uid())>=20 then raise exception 'Device limit';end if;
 insert into flow_private.devices(owner_id,sub) values(auth.uid(),subscription);
 return pub;
end $$;
revoke all on function public.flow_push_device from public,anon;
grant execute on function public.flow_push_device to authenticated;


-- Never return the ticket, subscription, medication text or push keys.
create table flow_private.delivery(
 request_id uuid not null, device uuid not null, account uuid not null,
 sent timestamptz not null, kind text not null, slots text[], status integer,
 primary key(request_id,device)
);
revoke all on flow_private.delivery from public,anon,authenticated;
alter table flow_private.delivery enable row level security;
create index delivery_time on flow_private.delivery(sent);
create function flow_private.log_delivery() returns trigger language plpgsql security definer set search_path='' as $$
begin
 delete from flow_private.delivery where sent<now()-interval '30 days';
 insert into flow_private.delivery(request_id,device,account,sent,kind,slots)
 select new.token,d.id,d.owner_id,new.created,coalesce(new.notice->>'kind','rx'),
 array(select distinct m[1] from regexp_matches(new.notice->>'body','([0-2][0-9]:[0-5][0-9])','g') m order by 1)
 from flow_private.devices d where d.id=any(new.ids);
 return new;
end $$;
revoke all on function flow_private.log_delivery from public,anon,authenticated;
create trigger delivery_start after insert on flow_private.tickets for each row
 when (new.ids is not null) execute function flow_private.log_delivery();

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
   update flow_private.delivery h set status=r.status
    from jsonb_to_recordset(results) as r(id uuid,status int)
    where h.request_id=ticket and h.device=r.id and r.id=any(ids_to_send);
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

revoke all on function public.flow_push_job from public,anon,authenticated;

create function public.flow_push_status(current_endpoint text default '') returns jsonb
language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or not exists(select 1 from public.fluid_members where role='admin' and email=lower(auth.jwt()->>'email')) then raise exception 'Forbidden'; end if;
 return jsonb_build_object(
 'devices',coalesce((select jsonb_agg(jsonb_build_object(
 'id',left(id::text,8),'here',sub->>'endpoint'=current_endpoint,
 'platform',case when sub->>'endpoint' like 'https://fcm.googleapis.com/%' then 'Chrome' else 'Apple' end,
 'status',last_status,'meals',meals) order by id)
 from flow_private.devices where owner_id=auth.uid()),'[]'::jsonb),
 'logs',coalesce((select jsonb_agg(x order by x.sent desc) from (
 select left(device::text,8) id, to_char(sent at time zone 'Asia/Ho_Chi_Minh','YYYY-MM-DD HH24:MI') sent,
 kind,slots,status, sent<now()-interval '2 minutes' expired
 from flow_private.delivery where account=auth.uid() and sent>=now()-interval '30 days' order by sent desc limit 100
 ) x),'[]'::jsonb));
end $$;
revoke all on function public.flow_push_status from public,anon;
grant execute on function public.flow_push_status to authenticated;
