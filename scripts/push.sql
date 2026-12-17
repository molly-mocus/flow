begin;
set local app.email='admin@test.invalid';
insert into flow_private.push_config values ('{"publicKey":"test"}');
do $$
declare
 sub jsonb:=jsonb_build_object('endpoint','https://fcm.googleapis.com/fcm/send/abc:xyz','keys',jsonb_build_object('auth',repeat('b',22),'p256dh',repeat('a',87)));
 d uuid; t uuid; h jsonb;
begin
 begin
  perform public.flow_push_device(sub||'{"endpoint":"https://fcm.googleapis.com.example.org/fcm/send/test"}');
  raise exception 'invalid host accepted';
 exception when others then if sqlerrm<>'Invalid subscription' then raise;end if;end;
 perform public.flow_push_device(sub);
 perform public.flow_push_device(sub);
 select id into strict d from flow_private.devices;
 insert into flow_private.tickets(ids,notice) values(array[d],'{"kind":"rx","body":"19:00 · TESTMED · 19:00"}') returning token into t;
 perform public.flow_push_job(t);
 perform public.flow_push_job(t,null,jsonb_build_array(jsonb_build_object('id',d,'status',201)));
 h:=public.flow_push_status(sub->>'endpoint');
 if h#>>'{logs,0,status}' is distinct from '201' or h#>>'{logs,0,slots,0}' is distinct from '19:00' or h#>>'{devices,0,here}' is distinct from 'true' or h::text ~ 'TESTMED|googleapis|keys' then raise exception 'incorrect status %',h;end if;
 insert into flow_private.tickets(ids,notice) values(array[d],'{"kind":"meal"}') returning token into t;
 perform public.flow_push_job(t);
 perform public.flow_push_job(t,null,jsonb_build_array(jsonb_build_object('id',d,'status',410)));
 if exists(select from flow_private.devices) or not exists(select from flow_private.delivery where status=410) then raise exception 'expired device';end if;
 perform set_config('app.email','viewer@test.invalid',true);
 begin
  perform public.flow_push_status();
  raise exception 'viewer access';
 exception when others then if sqlerrm<>'Forbidden' then raise;end if;end;
end $$;
rollback;
