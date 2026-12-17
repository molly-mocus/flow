alter table public.flow_medication
 add column drip_rate integer,
 add column drop_factor integer,
 add constraint flow_drip_pair check (
 (drip_rate is null and drop_factor is null) or
 (drip_rate is not null and drop_factor is not null and slot='' and category is not null and category like 'Truyền · %'
 and drip_rate>0 and drop_factor>0 and dose is not null and dose ~ '^[0-9]+([.][0-9]+)? ml$'));
grant insert(drip_rate,drop_factor) on public.flow_medication to authenticated;
