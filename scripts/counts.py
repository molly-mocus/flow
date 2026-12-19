"""Browser regression with synthetic data and no live endpoints."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    page = browser.new_page(viewport={"width": 375, "height": 812})
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: (errors.append(d.message), d.dismiss()))
    page.route("**/*",lambda r: r.fulfill(content_type="text/html",body=Path("index.html").read_bytes())
               if r.request.url=="https://preview.invalid/" else r.abort())
    page.goto("https://preview.invalid/")
    page.evaluate("""()=>{
      cloudRole='admin';cloudUser={email:'test@example.invalid'};rxLoaded=true;
      showRole();
      const meal={kind:'meal',when:'2025-05-12T10:36',meds:[],water:0,flush:0,medWater:0,milk:0,porridge:0};
      const urine={kind:'out',outType:'Nước tiểu',outVol:435};
      records=[{porridge:250,milk:250},{porridge:200},{milk:250},{water:10},{medWater:5},
        urine,urine,{...urine,accuracy:'Chưa đo'},{kind:'stool',stoolCount:2},{kind:'stool',stoolCount:1}]
        .map((r,i)=>({...meal,...r,id:String(i)}));
      selectReportDay('2025-05-12');tab('report')
    }""")
    assert page.inner_text('#foodN')=='3 cữ'
    assert page.inner_text('#urineN')=='3 lần'
    assert page.inner_text('#stoolN')=='3 lần'
    assert page.inner_text('#outTotal')=='870'
    for w,h in [(1536,960),(1280,680),(375,812)]:
        page.set_viewport_size({'width':w,'height':h})
        page.wait_for_function("!!document.querySelector('#centerColumn')===(innerWidth>=1100)")
        assert page.is_visible('#journal .journal-header #dailyCounts')
        assert page.locator('#fluidDetail').count()==0
        assert page.evaluate("$('dailyCounts').scrollWidth<=$('dailyCounts').clientWidth")
        page.evaluate("tab('entry')")
        assert not page.is_visible('#dailyCounts')
        page.evaluate("tab('report')")
    page.evaluate("selectReportDay('2025-05-13')")
    assert page.inner_text('#urineN')=='0 lần'
    assert not errors,errors
    print('OK: fluid counts, mixed meals, unmeasured urine, stool counts, responsive layout')
