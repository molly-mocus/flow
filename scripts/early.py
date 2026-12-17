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
    dialogs=[]
    def handle(dialog):
        dialogs.append(dialog.message)
        if len(dialogs)==1:
            dialog.dismiss()
        else:
            dialog.accept()
    page.on('dialog',handle)
    page.route("**/*",lambda r:r.fulfill(content_type="text/html",body=Path("index.html").read_bytes())
               if r.request.url=="https://preview.invalid/" else r.abort())
    page.clock.set_fixed_time('2026-05-01T08:30:00+07:00')
    page.goto('https://preview.invalid/')
    page.evaluate("""()=>{
      cloudRole='admin';cloudUser={email:'test@example.invalid'};rxLoaded=true;
      rxRows=['09:00','10:00','10:00','11:00'].map((time,i)=>({
        seq:i+1,day:rxToday(),plan:'p'+i,name:'Test '+i,dose:'1',enabled:true,remind:true,
        times:[time],with_meal:i===3,combo_id:i===1||i===2?'c':null,combo_name:i===1||i===2?'Combo':null
      }));
      db=async(path,{body})=>body.map((r,i)=>({...r,seq:rxRows.length+i+1,actor:cloudUser.email}));
      showRole();selectReportDay(rxToday());tab('report')
    }""")
    first=page.locator('.doseTime').first
    first.locator('summary').click()
    first.locator('.primary').click()
    assert 'Sớm 30 phút' in dialogs[0] and '09:00' in dialogs[0] and '08:30' in dialogs[0]
    assert page.evaluate('rxRows.length')==4
    first.locator('.primary').click()
    assert page.evaluate("rxRows.at(-1).slot==='09:00'&&rxRows.at(-1).actual==='08:30'")
    combo=page.locator('.doseTime').nth(1)
    combo.locator('summary').click()
    assert not combo.get_by_text('Bỏ qua combo').count()
    combo.get_by_text('Đã uống combo',exact=False).click()
    assert 'Sớm 90 phút' in dialogs[-1] and 'Test 1' in dialogs[-1] and 'Test 2' in dialogs[-1]
    assert page.evaluate("rxRows.slice(-2).every(r=>r.slot==='10:00'&&r.actual==='08:30')")
    page.evaluate("tab('entry')")
    page.locator('#mealRx details').first.evaluate('el=>el.open=true')
    page.click('#mealRxList button')
    assert len(dialogs)==4 and 'Sớm 150 phút' in dialogs[-1]
    assert page.evaluate("rxRows.at(-1).slot==='11:00'&&rxRows.at(-1).actual==='08:30'")
    page.evaluate("tab('report');editRx(rxSlots(rxToday())[0])")
    page.fill('#rxTime','08:31')
    page.click('#rxEdit .primary')
    assert 'tương lai' in page.inner_text('#rxError')
    assert page.evaluate('rxRows.length')==8
    page.click('#rxCancel')
    page.clock.set_fixed_time('2026-05-01T11:15:00+07:00')
    assert page.evaluate("()=>{renderRx();return rxSent.size===0&&$('rxAlert').hidden&&rxSlots(rxToday()).every(s=>s.done)}")
    page.evaluate("selectReportDay(shiftDay(rxToday(),1))")
    assert not page.locator('.doseTime button').count()
    assert not errors,errors
    print('OK: early single, combo, meal, cancellation, future time, reminder suppression')
