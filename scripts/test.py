"""Exercise the real HTML with all remote calls intercepted."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

html = Path("index.html").read_bytes()
assert b"sb_secret_" not in html and b"service_role" not in html
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    for host, prod in [("preview.vercel.app", False), ("fluid-tracker-xi.vercel.app.evil.invalid", False),
                       ("fluid-tracker-xi.vercel.app", True), ("fluid-tracker-molly-mocus-projects.vercel.app", True)]:
        url = "https://" + host + "/"
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors, calls = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def intercept(route):
            if route.request.url == url:
                route.fulfill(content_type="text/html", body=html)
            else:
                calls.append(route.request.url.split("?")[0])
                route.abort()

        page.route("**/*", intercept)
        page.goto(url)
        page.locator("#authGate").wait_for(timeout=5000)
        assert page.title() == "Flow" and page.locator("#appMain").is_hidden()
        assert page.locator("#googleLogin").is_enabled() == prod
        assert page.evaluate("production") == prod
        assert page.evaluate("SB") == ("https://wqbunsdmvloaeflaeovq.supabase.co" if prod else "https://offline.invalid")
        assert page.evaluate("""() => [
          amount({kind:'meal',porridge:20,milk:30,water:10,flush:5,medWater:5}),
          amount({kind:'iv',actual:50,ivFlush:5}),
          amount({kind:'out',outVol:60}),
          amount({kind:'out',accuracy:'Chưa đo'}),
          amount({kind:'stool'}),
          validImport({kind:'out',id:'x',when:'2026-01-01',outVol:-1})
        ]""") == [70, 55, 60, None, None, False]
        assert not errors and not calls, (errors, calls)
        if not prod:
            page.evaluate("""()=>{
 cloudRole='admin';cloudUser={id:'drip-test'};rxLoaded=true;records=[];
 const now=Math.floor(Date.now()/60000)*60000;
 const p={seq:1,plan:'t',category:'Truyền · Test',drug:'Test',strength:'500 ml',dose:'500 ml',drip_rate:50,drop_factor:20,day:rxToday(),enabled:true,times:['00:00']};
 const log={seq:2,revision:1,plan:'t',slot:'00:00',day:rxToday(),outcome:'taken',actual:'00:00',recorded_at:new Date(now-100*60000).toISOString()};
 rxRows=[p,log];
 const assert=(v,msg)=>{if(!v)throw Error(msg)};
 const s={p,log,done:true,day:log.day,slot:log.slot,late:1};
 const open=()=>{const row=infusionReminder([s],true,new Set());row.querySelector('.doseInfo button').click();return $('dripEditor')};
 const save=d=>d.querySelector('button.primary').click();
 assert(dripEnd(p,log)===now+100*60000,'base');
 let d=open(),mode=d.querySelector('select');mode.value='progress';mode.onchange();
 d.querySelector('input[type=number]').value=300;save(d);
 assert(dripEnd(p,log)===now+150*60000,'progress');
 d.remove();d=open();
 const t=d.querySelector('input'),v=t.value;t.value='2099-01-01T01:00';save(d);assert(d.open,'future');
 t.value=v;save(d);assert(!dripEnd(p,log)&&dripLabel(s).includes('100 phút'),'finish');
 const next={...log,seq:3,recorded_at:new Date(now+60000).toISOString(),day:'2099-01-01'};
 assert(dripPrediction(p,next).source,'learn');
 assert(!dripPrediction({...p,drip_rate:40},next).source,'rate');
 rxRows.push({...log,seq:4,outcome:'undo'});
 assert(!dripPrediction(p,next).source,'undo');
 const midnight={...log,seq:5,recorded_at:'2026-01-01T23:00:00+07:00'};
 assert(endClock(dripEnd(p,midnight))==='2026-01-02 02:20','midnight');
 localStorage.removeItem(dripKey(log))
 const salt={...p,drug:'NaCl 0,9%',category:'Truyền · Dịch duy trì / điện giải',name:'Truyền · NaCl 0,9%',times:['07:00']};
 rxRows=[];records=[];
 beginRx([salt,salt],false,true,true);setClocks([['07','00']]);
 let rows;
 let message='';
 window.confirm=text=>{message=text;return false};
 $('rxForm').onsubmit({preventDefault(){}});
 assert(!rows&&message.includes('2 chai/ngày'),'cancel duplicate confirmation');
 window.confirm=()=>true;
 saveRx=batch=>{rows=batch};
 $('rxForm').onsubmit({preventDefault(){}});
 assert(rows?.length===2&&rows[0].plan!==rows[1].plan,'two bottles '+$('rxFeedback').textContent);
 assert(rows[0].drug===rows[1].drug&&rows[1].name.endsWith('Chai 2/2'),'labels');
 rxRows=rows.map((r,i)=>({...r,seq:i+1,recorded_at:new Date(now).toISOString()}));
 rxRows.push({...log,plan:rows[0].plan,slot:'07:00',seq:3});
 const slots=rxSlots(rxToday());
 assert(slots.length===2&&slots[0].done&&!slots[1].done,'independent confirmation');
 const pair=infusionReminder(slots,true,new Set());
 assert(pair.querySelectorAll('.ivPart').length===2&&!pair.querySelector(':scope > button'),'two rows');
 const second={...log,plan:rows[1].plan,revision:2,slot:'07:00',seq:4};
 rxRows.push(second);
 assert(rxSlots(rxToday()).every(x=>x.done),'both confirmed');
 rxRows.push({...second,seq:5,outcome:'undo'});
 assert(!rxSlots(rxToday())[1].done&&rxSlots(rxToday())[0].done,'undo second only');
}
""")
            assert not errors and not calls, (errors, calls)
        page.close()
    browser.close()
print("OK: production aliases, preview isolation, login gate, volumes and import")
