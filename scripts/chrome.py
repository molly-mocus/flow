from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    page = browser.new_page()
    page.set_default_timeout(4000)
    errors = []
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.route("**/*",lambda r:r.fulfill(content_type="text/html",body=Path("index.html").read_bytes())
               if r.request.url=="https://preview.invalid/" else r.abort())
    page.add_init_script("""(()=>{
      localStorage.setItem('flow-rx-notify','yes');
      window.Notification={permission:'granted',requestPermission:async()=>'granted'};
      window.PushManager=class {};
      const sub={toJSON:()=>({endpoint:'https://fcm.googleapis.com/fcm/send/test:123'}),unsubscribe:async()=>true};
      const reg={pushManager:{getSubscription:async()=>window.active?sub:null,subscribe:async()=>sub},
        getNotifications:async()=>[],showNotification:async()=>window.duplicate=true};
      Object.defineProperty(navigator,'serviceWorker',{value:{ready:Promise.resolve(reg),
        register:async()=>reg,getRegistration:async()=>reg,addEventListener(){}}});
    })()""")
    page.goto("https://preview.invalid/")
    page.evaluate("""()=>{
      cloudRole='admin';cloudUser={email:'test@example.invalid'};showRole();tab('settings');
      db=async(path,{body})=>{
        if(path.endsWith('flow_push_status'))return {devices:window.active?[{platform:'Chrome',id:'abc',here:true,status:201}]:[],
          logs:[{id:'abc',kind:'rx',sent:'2026-12-17 19:15',slots:['19:00'],status:503}]};
        if(path.endsWith('flow_meal_push'))return false;
        if(body.subscription) window.active=!body.remove_device;
        return 'A'.repeat(87)
      };
      $('rxSettings').open=true
    }""")
    page.wait_for_function('()=>!!pushReady')
    page.click('#pushUpgrade')
    page.wait_for_function('()=>backgroundPush() && window.active')
    page.click('#pushInfo summary')
    page.wait_for_function("()=>$('pushLog').textContent.includes('Máy này')")
    assert '503' in page.inner_text('#pushLog') and '19:00' in page.inner_text('#pushLog')
    page.evaluate("""rxLoaded=true;rxRows=[{seq:1,day:rxToday(),plan:'a',name:'Test',enabled:true,remind:true,slot:'',times:['00:00']}];rxCheck()""")
    assert page.evaluate("!window.duplicate && rxSent.size>0")
    page.click('#rxNotify')
    page.wait_for_function('()=>!backgroundPush()&&!window.active')
    page.evaluate("""()=>{
      localStorage.setItem('flow-rx-notify','yes');
      window.notices=[];
      navigator.serviceWorker.ready.then(reg=>reg.showNotification=(title,opts)=>notices.push(opts.tag));
      rxSent.clear();rxCheck();tab('settings');tab('report');rxCheck();
      stockNotice('test',[{name:'Paper'}]);stockNotice('test',[{name:'Paper'}]);
    }""")
    assert page.evaluate("notices.sort().join()")=='flow-rx,flow-stock'
    assert page.is_visible('#desktopBell summary') and not page.is_visible('#rxAlert')
    page.click('#desktopBell summary')
    assert page.is_visible('#rxAlert')
    assert not errors,errors
    browser.close()
