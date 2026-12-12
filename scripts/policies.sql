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
