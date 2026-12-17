begin;
set local role authenticated;
set local app.email='admin@test.invalid';
insert into flow_glucose(id,payload) values ('12345678-1234-1234-1234-123456789abd','{"id":"12345678-1234-1234-1234-123456789abd","when":"2026-01-01T08:15","value":5.6,"unit":"mmol/L","context":"Lúc đói","note":""}');
do $$begin
 begin
  update flow_glucose set payload=payload||'{"unit":"ml"}';
  raise exception 'wrong unit';
 exception when check_violation then null;end;
end$$;
set local app.email='viewer@test.invalid';
do $$begin
 assert (select count(*) from flow_glucose)=1;
 delete from flow_glucose;
 assert not found;
 update flow_glucose set payload=payload;
 assert not found;
end$$;
set local app.email='other@test.invalid';
do $$begin assert not exists(select from flow_glucose);end$$;
rollback;
