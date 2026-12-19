function reminderTitle(body,meal,finish){
  const lines=body.split('\n');
  if(meal)return '🍽️ Giờ ăn'+(body.match(/\d\d:\d\d/)?.[0]?' · '+body.match(/\d\d:\d\d/)[0]:'');
  if(finish&&lines[0].endsWith('Kiểm tra túi truyền.'))lines.shift();
  const first=lines[0]?.replace(/^(Chưa xác nhận|Kiểm tra túi truyền) · /,'');
  const detail=first&&(finish||/^\d\d:\d\d/.test(first))?first:'';
  return (finish?'💧 ':'💊 ')+(detail||(finish?'Kiểm tra dịch truyền':'Lịch thuốc'))+(lines.length>1?' +'+(lines.length-1):'')
}
// No fetch handler or storage of patient data.
self.addEventListener('notificationclick',event=>{
  event.notification.close();
  event.waitUntil((async()=>{
    const windows=await self.clients.matchAll({type:'window',includeUncontrolled:true});
    const page=windows.find(w=>new URL(w.url).pathname==='/'&&!new URL(w.url).hash);
    if(!page)return self.clients.openWindow('/');
    await page.focus();
    page.postMessage(event.notification.tag==='flow-stock'?'open-stock':event.notification.tag?.startsWith('flow-meal')?'open-meal':'open-rx');
  })());
});

self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('push',event=>{
  const raw=event.data?.text();
  let notice;
  try{notice=JSON.parse(raw)}catch{}
  const meal=notice?.kind==='meal'||raw==='meal',finish=notice?.kind==='finish';
  const title=reminderTitle(typeof notice?.body==='string'?notice.body:'',meal,finish);
  event.waitUntil(self.registration.showNotification(title,{
    body:notice?.body||(meal?'Đến cữ ăn. Ghi lượng thực dùng.':'Có lịch thuốc chưa xác nhận. Kiểm tra trước khi dùng.'),
    tag:finish?'flow-finish':meal?'flow-meal':'flow-rx',icon:meal?'/meal.png':'/pill.png',renotify:true
  }));
});
