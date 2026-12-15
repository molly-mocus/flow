alter table public.flow_medication
  add column detached boolean,
  add column combo_id uuid,
  add column combo_name text,
  add column category text,
  add column drug text,
  add column strength text,
  add constraint valid_medication_combo check (
    (combo_id is null and combo_name is null)
    or (slot='' and combo_id is not null and combo_name is not null and length(trim(combo_name)) between 1 and 60)
  ),
  add constraint medication_labels check (
    length(category)<=100 and length(drug)<=100 and length(strength)<=100
  );
grant insert(detached,combo_id,combo_name,category,drug,strength) on public.flow_medication to authenticated;
