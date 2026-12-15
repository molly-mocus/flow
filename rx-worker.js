// No fetch handler or storage of patient data.
self.addEventListener('notificationclick',event=>{
  event.notification.close();
  event.waitUntil((async()=>{
    const windows=await self.clients.matchAll({type:'window',includeUncontrolled:true});
    const page=windows.find(w=>new URL(w.url).pathname==='/'&&!new URL(w.url).hash);
    if(!page)return self.clients.openWindow('/');
    await page.focus();
    page.postMessage('open-rx');
  })());
});
