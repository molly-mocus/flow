-- Only devices explicitly subscribed by a current admin are eligible.
select cron.schedule('flow-iphone-reminders','* * * * *',
  'select flow_private.tick() where exists (select 1 from flow_private.devices)');
