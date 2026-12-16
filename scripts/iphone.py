"""Browser regression with synthetic data and no live endpoints."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    page = browser.new_page(viewport={"width": 375, "height": 812})
    page.set_default_timeout(2400)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: (errors.append(d.message), d.dismiss()))
    page.route("**/*",lambda r: r.fulfill(content_type="text/html",body=Path("index.html").read_bytes())
               if r.request.url=="https://preview.invalid/" else r.abort())
    page.add_init_script("""(()=>{
      Object.defineProperty(navigator,'standalone',{value:true});
      Object.defineProperty(navigator,'platform',{value:'iPhone'});
      Object.defineProperty(navigator,'userAgent',{value:'iPhone'});
      window.Notification={permission:'granted'};
      window.PushManager=class {};
      const sub={toJSON:()=>({endpoint:'test'}),unsubscribe:async()=>true};
      const reg={pushManager:{getSubscription:async()=>sub,subscribe:async opts=>{
        if(opts.applicationServerKey.length!==65||!opts.userVisibleOnly)throw Error();
        return sub
      }},showNotification:async()=>window.testShown=true,getNotifications:async()=>[]};
      Object.defineProperty(navigator,'serviceWorker',{value:{ready:Promise.resolve(reg),
        register:async()=>reg,getRegistration:async()=>reg,addEventListener(){}}});
    })()""")
    page.goto("https://preview.invalid/")
    page.evaluate("""()=>{
      cloudRole='admin';cloudUser={email:'test@example.invalid'};showRole();tab('settings');
      window.ops=[];db=async(path,opt)=>{ops.push(opt.body);return 'A'.repeat(87)};
      $('rxSettings').open=true
    }""")
    page.wait_for_function('()=>!!pushReady')
    page.click('#rxNotify')
    assert page.evaluate('applePush() && ops[1].subscription.endpoint==="test"')
    page.click('#rxTest')
    assert page.evaluate('window.testShown')
    page.click('#rxNotify')
    assert page.evaluate('!applePush() && ops[2].remove_device')
    assert not errors,errors
    browser.close()
print("OK: simulated iPhone setup, local test and unsubscribe")
