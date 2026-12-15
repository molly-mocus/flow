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
      db=async(path,{body})=>[body].flat().map((r,i)=>({...r,seq:rxRows.length+i+1,actor:cloudUser.email}));
      showRole();selectReportDay(rxToday());tab('settings')
    }""")
    page.click('#rxSettings summary')
    page.click('#rxAdd')
    page.evaluate("""()=>{
      const med={name:'Thuốc A',strength:'10 mg',dose:'1 viên'};
      records=[{when:'2026-01-01T09:00',meds:[med,med,{...med,dose:'½ viên'}]}];
      renderRx()
    }""")
    assert page.locator('#rxChoice optgroup').first.locator('option').count()==2
    page.select_option('#rxChoice',label='Thuốc A 10 mg · ½ viên')
    assert page.input_value('#rxDose')=='½ viên'
    page.select_option('#rxChoice',label='Betaloc ZOK 50 mg')
    assert page.input_value('#rxName')=='Betaloc ZOK 50 mg' and not page.input_value('#rxDose')
    page.select_option('#rxChoice','other')
    assert page.is_visible('#rxName')
    page.select_option('#rxChoice',label='Thuốc A 10 mg · 1 viên')
    assert page.input_value('#rxDose')=='1 viên'
    page.evaluate("records=[];renderRx()")
    assert page.input_value('#rxName')=='Thuốc A 10 mg'
    page.fill('#rxTimes','00:00, 19:00')
    page.click('#rxForm .primary')
    page.wait_for_selector('#rxForm',state='hidden')
    page.evaluate("tab('report')")
    page.locator('#rxList .primary').first.click()
    assert '1/2' in page.inner_text('#rxCount')
    assert 'test@example.invalid' in page.inner_text('#rxList')
    page.locator('#rxList button').first.click()
    page.fill('#rxTime','00:00')
    page.click('#rxEdit .primary')
    assert 'Đã uống 00:00' in page.inner_text('#rxList')
    page.evaluate("tab('settings')")
    page.click('#rxPlans button')
    page.fill('#rxDose','½ viên')
    page.click('#rxForm .primary')
    assert page.evaluate("""()=>[rxSlots(rxToday())[0].p.dose,
      rxSlots(shiftDay(rxToday(),1))[0].p.dose,rxRows.length]""")==['1 viên','½ viên',4]
    page.evaluate("cloudRole='viewer';showRole()")
    assert not page.locator('#rxList button').count()
    assert page.inner_text('#inTotal')=='0'
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    print('OK: schedule, confirmation, corrected time, dose history, viewer, fluid isolation')
