set role authenticated;
set app.email='admin@test.invalid';
do $$
declare
  d date:=(now() at time zone 'Asia/Ho_Chi_Minh')::date;
  id uuid:=gen_random_uuid();
  v bigint;
begin
  insert into flow_medication(plan,day,name,times,enabled,remind)
    values(id,d,'A',array['07:00'],true,true) returning seq into v;
  insert into flow_medication(plan,day,revision,slot,outcome,actual) values(id,d,v,'07:00','taken','00:00');
  begin
    insert into flow_medication(plan,day,revision,slot,outcome,actual) values(id,d,v,'07:00','taken','00:00');
    raise exception 'duplicate accepted';
  exception when raise_exception then if sqlerrm<>'invalid or stale dose' then raise; end if;
  end;
  begin
    insert into flow_medication(plan,day,previous,name,times,enabled,remind)
      values(id,d,v,'B',array['08:00'],true,true);
    raise exception 'history overwritten';
  exception when raise_exception then if sqlerrm<>'invalid or stale plan' then raise; end if;
  end;
  insert into flow_medication(plan,day,previous,name,times,enabled,remind)
    values(id,d+1,v,'B',array['08:00'],true,true);
  perform set_config('app.email','viewer@test.invalid',true);
  assert (select count(*) from flow_medication where plan=id)=3;
  begin
    insert into flow_medication(plan,day,name,times,enabled,remind)
      values(gen_random_uuid(),d,'C',array['07:00'],true,true);
    raise exception 'viewer wrote medication';
  exception when insufficient_privilege then null;
  end;
end$$;
reset role;

set role authenticated;
set app.email='admin@test.invalid';
do $$
declare
  c uuid:=gen_random_uuid();
  d date:=(now() at time zone 'Asia/Ho_Chi_Minh')::date;
begin
  insert into flow_medication(plan,day,name,category,drug,strength,combo_id,combo_name,times,enabled,remind,detached)
    select gen_random_uuid(),d,n,'Test',n,'',c,'Morning',array['07:00'],true,true,false
    from unnest(array['X','Y']) n;
  assert (select count(*) from flow_medication where combo_id=c)=2;
  assert (select count(*) from flow_medication where combo_id is null)>=3;
end$$;
reset role;

-- A second device may import a local observation only if no newer version exists.
set role authenticated;
set app.email='admin@test.invalid';
do $$
declare
  d date:=(now() at time zone 'Asia/Ho_Chi_Minh')::date;
  id uuid:=gen_random_uuid();
  v bigint;
  s bigint;
begin
  insert into flow_medication(plan,day,name,category,drug,strength,dose,times,enabled,remind)
    values(id,d,'Truyền · Test','Truyền · Test','Test','500 ml','500 ml',array['00:00'],true,true)
    returning seq into v;
  insert into flow_medication(plan,day,revision,slot,outcome,actual)
    values(id,d,v,'00:00','taken','00:00') returning seq into s;
  insert into flow_drip(start_seq,version) values(s,1);
  begin
    insert into flow_drip(start_seq,version) values(s,1);
    raise exception 'stale import accepted';
  exception when raise_exception then if sqlerrm<>'invalid or stale infusion observation' then raise; end if;
  end;
  insert into flow_drip(start_seq,version,pause_action) values(s,2,'pause');
  assert (select paused_at is not null from flow_drip where start_seq=s and version=2);
  begin
    insert into flow_drip(start_seq,version,pause_action) values(s,3,'pause');
    raise exception 'duplicate pause accepted';
  exception when raise_exception then if sqlerrm<>'already paused' then raise; end if;
  end;
  insert into flow_drip(start_seq,version,pause_action) values(s,3,'resume');
  assert (select paused_at is null and last_resume is not null from flow_drip where start_seq=s and version=3);
  assert not has_table_privilege('anon','public.flow_drip','select');
  assert not has_table_privilege('authenticated','public.flow_drip','update');
end$$;
reset role;
