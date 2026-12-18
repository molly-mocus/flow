-- Existing daily patient metrics table. Older observations have unknown times.
alter table if exists public.fluid_patient_metrics
  add column weight_time time(0) check (weight_time < time '24:00');
