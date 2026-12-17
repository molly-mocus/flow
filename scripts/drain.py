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
    page.evaluate("""()=>{
      cloudRole='admin';cloudUser={email:'test@example.invalid'};rxLoaded=true;
      cloudWrite=async r=>{records=records.filter(x=>x.id!==r.id).concat(r);return true};
      const d={kind:'out',outType:'Dẫn lưu dưới gan',accuracy:'Đo thực tế'};
      records=[{...d,id:'first',when:'2025-01-01T06:00',outVol:10,drainAccountDate:'2024-12-31'}];
      showRole();tab('entry')
    }""")
    page.click('[data-kind=out]')
    page.select_option('#outType','Dẫn lưu dưới gan')
    page.evaluate("manualTime=true;$('when').value='2025-01-02T18:00';syncDrainAccount()")
    page.fill('#outVol','700')
    page.select_option('#drainAccountDay','pending')
    page.evaluate("$('form').requestSubmit()")
    assert page.evaluate("records.length===2 && dailyFluid(selected()).O===0"),errors
    page.evaluate("""records.push({...records[0],id:'next',when:'2025-01-03T06:00',outVol:100,drainAccountDate:'2025-01-02'});
      selectReportDay('2025-01-03')""")
    page.click('#drainQueue button')
    assert page.input_value('#outVol')=='700'
    page.select_option('#drainAccountDay','split')
    assert page.input_value('#drainStart')=='2025-01-01T06:00'
    page.evaluate("$('form').requestSubmit()")
    assert page.evaluate("records.length===3 && !records.some(r=>r.drainPending)"),errors
    for day,expected in [('2024-12-31',10),('2025-01-01',466.67),('2025-01-02',333.33),('2025-01-03',0)]:
        assert abs(page.evaluate("day=>{selectReportDay(day);return dailyFluid(selected()).O}",day)-expected)<.001
    assert page.evaluate("drainShares('2025-01-01T06:00','2025-01-02T06:00',700).length===1")
    assert page.evaluate("""()=>{$("rangeFrom").value="2025-01-01";$("rangeTo").value="2025-01-02";return rangeData().stats[1]}""")=="Ra 800 ml"
    assert not errors,errors
    browser.close()
