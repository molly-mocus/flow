"""Exercise link encryption, viewer isolation and revocation without contacting production."""
import json
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    base="https://fluid-tracker-xi.vercel.app/"
    errors=[]
    encrypted={}
    def client():
        page=browser.new_page(viewport={"width":390,"height":844})
        page.set_default_timeout(4000)
        page.on("pageerror",lambda error:errors.append(str(error)))
        def route(req):
            url=req.request.url
            if url.split("#")[0]==base:
                req.fulfill(content_type="text/html",body=Path("index.html").read_bytes())
            elif url.endswith('/rpc/flow_open_report'):
                import hashlib
                token=req.request.post_data_json["access_token"]
                assert hashlib.sha256(token.encode()).hexdigest()==encrypted["token_hash"]
                req.fulfill(content_type="application/json",body=json.dumps(encrypted.get("row")),headers={"Access-Control-Allow-Origin":"*"})
            else:
                errors.append(url.split("?")[0]);req.abort()
        page.route("**/*",route)
        return page
    page=client()
    page.goto(base)
    page.wait_for_selector("#authGate")
    page.evaluate("""() => {
      cloudRole='admin';cloudUser={email:'test@example.invalid',id:'demo'};
      $('day').value='2026-01-01';
      records=[{id:'x',kind:'meal',when:'2026-01-01T08:00',route:'Sonde',porridge:100,milk:0,water:0,flush:0,medWater:0,meds:[],porridgeDensity:90}];
      patientMetrics={'2026-01-01':{energy_target:1500,target_mode:'manual'}};
      vitalRows=[6,12,18].map((h,i)=>({id:crypto.randomUUID(),slot:['am','extra','pm'][i],when:'2026-01-01T'+String(h).padStart(2,'0')+':15',sys:[122,129,115][i],dia:[73,76,68][i],pulse:[68,80,74][i],note:''}));
      showRole();$('patientName').value='Nguyễn Minh An';
      db=async (path,opt)=>{
        if(opt.method==='DELETE'){window.revoked=true;return}
        window.saved=opt.body;
        return [{id:'demo',expires_at:new Date(Date.now()+3600000).toISOString()}]
      }
    }""")
    assert page.evaluate("getComputedStyle(document.body).backgroundColor")=="rgb(20, 20, 20)"
    page.click("#doctorExport")
    page.click("#shareBox summary")
    page.click("#linkCreate")
    page.wait_for_selector("#linkUrl")
    link=page.input_value("#linkUrl")
    saved=page.evaluate("saved")
    assert saved["hours"]==24 and saved["kind"]=="day"
    assert "Nguyễn" not in str(saved) and link.split('.')[-1] not in str(saved)
    encrypted.update(token_hash=saved["token_hash"],row=dict(ciphertext=saved["ciphertext"]))
    encrypted["row"]["expires_at"]=page.evaluate("new Date(Date.now()+3600000).toISOString()")
    viewer=client()
    viewer.goto(link)
    viewer.wait_for_selector("#sharedReport img")
    assert viewer.locator("#appMain").is_hidden() and viewer.locator("#authGate").is_hidden()
    assert viewer.locator("#sharedReport img").first.get_attribute("src")==page.locator("#doctorPages img").first.get_attribute("src")
    viewer.goto(base)
    viewer.goto(link[:-1]+("a" if link[-1]!="a" else "b"))
    viewer.get_by_text("Không mở được báo cáo.",exact=False).wait_for()
    page.click("#linkRevoke")
    assert page.evaluate("revoked")
    encrypted["row"]=None
    viewer.goto(base)
    viewer.goto(link)
    viewer.get_by_text("đã hết hạn hoặc đã được thu hồi",exact=False).wait_for()
    assert not errors,errors
    browser.close()
print("OK: encrypted snapshot, no login, invalid key, revocation, dark background")
