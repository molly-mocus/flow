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

self.addEventListener('push',event=>{
  const meal=event.data?.text()==='meal';
  event.waitUntil(self.registration.showNotification(meal?'🍽️ Giờ ăn':'💊 Lịch thuốc',{
    body:meal?'Mở Flow để kiểm tra cữ ăn.':'Mở Flow để kiểm tra lịch trước khi dùng.',
    tag:meal?'flow-meal':'flow-rx',icon:meal?'/meal.png':'/pill.png'
  }));
});
