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
    page.goto("https://preview.invalid/")
    page.evaluate("""() => {
      cloudRole='admin';cloudUser={email:'test@example.invalid'};showRole();
      window.ops=[];
      db=async (path,opt={})=>{
        ops.push({path,opt});
        if(!opt.method)return [];
        return [{...opt.body,updated_at:'2026-01-01T01:00:00+00:00'}]
      }
    }""")
    page.click("#yesterday")
    page.click("#addAM")
    page.fill("#vWhen",page.input_value("#day")+"T06:00")
    for field,value in [("vsys","120"),("vdia","72"),("vpulse","69"),("vNote","<test>")]:
        page.fill("#"+field,value)
    page.click("#vitalForm button.primary")
    assert page.inner_text("#vProgress")=="1/2 cữ",errors
    assert "<test>" in page.inner_text("#vList")
    page.click("#doctorExport")
    page.fill("#patientName","Nguyễn Thị Minh Anh")
    page.click("#savePatient")
    assert page.locator("#doctorPages img").count()==1
    page.click("#doctorClose")
    assert page.inner_text("#inTotal")=="0"
    page.click("#vList button:first-of-type")
    page.fill("#vpulse","75")
    page.click("#vitalForm button.primary")
    assert page.evaluate("ops.some(x=>x.opt.method==='PATCH' && x.path.includes('&updated_at=eq.'))")
    page.evaluate("""async () => {
      await writeVital({id:'settings',am:'06:00',pm:'18:00',limits:{pulseMax:70}})
    }""")
    assert page.locator("#vList .alert").is_visible()
    page.click("#trend summary")
    for days in ["7","14","30"]:
        page.select_option("#vDays",days)
        assert page.locator("#vChart circle").count()==3
    page.fill("#start","07:00")
    page.dispatch_event("#start","change")
    assert page.inner_text("#vProgress")=="0/2 cữ"

    page.evaluate("tab('entry')")
    page.click("#quickVital")
    assert page.locator("#vitalForm").is_visible()
    page.evaluate("cloudRole='viewer';showRole()")
    assert page.locator("#vButtons").is_hidden()
    assert page.locator("#vitalForm").is_hidden()
    assert not errors,errors
    browser.close()
print("OK: daily vitals, edit stamps, PDF, viewer, thresholds and trends")
