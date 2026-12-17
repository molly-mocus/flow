// No fetch handler or storage of patient data.
self.addEventListener('notificationclick',event=>{
  event.notification.close();
  event.waitUntil((async()=>{
    const windows=await self.clients.matchAll({type:'window',includeUncontrolled:true});
    const page=windows.find(w=>new URL(w.url).pathname==='/'&&!new URL(w.url).hash);
    if(!page)return self.clients.openWindow('/');
    await page.focus();
    page.postMessage(event.notification.tag?.startsWith('flow-meal')?'open-meal':'open-rx');
  })());
});

self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('push',event=>{
  const raw=event.data?.text();
  let notice;
  try{notice=JSON.parse(raw)}catch{}
  const meal=notice?.kind==='meal'||raw==='meal',finish=notice?.kind==='finish';
  const title=finish?'💧 Kiểm tra dịch truyền':meal?'🍽️ Giờ ăn':'💊 Lịch thuốc';
  event.waitUntil(self.registration.showNotification(title,{
    body:notice?.body||(meal?'Đến cữ ăn. Ghi lượng thực dùng.':'Có lịch thuốc chưa xác nhận. Kiểm tra trước khi dùng.'),
    tag:finish?'flow-finish':meal?'flow-meal':'flow-rx',icon:meal?'/meal.png':'/pill.png',renotify:true
  }));
});
