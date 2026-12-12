set role authenticated;
set app.email='admin@test.invalid';
insert into flow_vitals(id,payload) values ('settings','{"id":"settings","am":"06:00","pm":"18:00","limits":{}}');
insert into flow_vitals(id,payload) values ('12345678-1234-1234-1234-123456789abc','{"id":"12345678-1234-1234-1234-123456789abc","sys":115,"dia":75,"pulse":71,"when":"2026-01-01T06:00","slot":"am","note":""}');
select updated_at as old_stamp from flow_vitals where id='settings' \gset
update flow_vitals set payload=payload||'{"am":"07:00"}' where id='settings';
update flow_vitals set payload=payload||'{"am":"08:00"}' where id='settings' and updated_at=:'old_stamp';
set app.email='viewer@test.invalid';
do $$begin
assert (select count(*) from flow_vitals)=2;
assert (select payload->>'am' from flow_vitals where id='settings')='07:00';
delete from flow_vitals;
assert not found;
update flow_vitals set payload=payload;
assert not found;
begin
insert into flow_vitals select * from flow_vitals limit 1;
raise exception 'Viewer inserted data';
exception when insufficient_privilege then null;
end;
end$$;
set app.email='unknown@test.invalid';
do $$begin assert (select count(*) from flow_vitals)=0; end$$;
set app.email='admin@test.invalid';
delete from flow_vitals;
insert into flow_report_links(token_hash,ciphertext,kind,hours)
values(encode(sha256(convert_to(repeat('a',64),'UTF8')),'hex'),repeat('x',80),'day',24);
set app.email='viewer@test.invalid';
do $$begin
  assert (select count(id) from flow_report_links)=0;
  delete from flow_report_links;
  assert not found;
  begin
    insert into flow_report_links(token_hash,ciphertext,kind,hours) values(repeat('b',64),repeat('x',80),'day',1);
    raise exception 'viewer created report';
  exception when insufficient_privilege then null; end;
end$$;
set role anon;
do $$begin
  assert not has_table_privilege('anon','public.flow_report_links','select');
  assert flow_open_report(repeat('b',64)) is null;
  assert flow_open_report(repeat('a',64))->>'ciphertext'=repeat('x',80);
end$$;
reset role;
update flow_report_links set expires_at=now()-interval '1 second';
set role anon;
do $$begin assert flow_open_report(repeat('a',64)) is null; end$$;
reset role;
update flow_report_links set expires_at=now()+interval '1 hour';
set role authenticated;
set app.email='admin@test.invalid';
delete from flow_report_links;
set role anon;
do $$begin assert flow_open_report(repeat('a',64)) is null; end$$;
