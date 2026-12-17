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
      rxRows=['A','B','C','D','E'].map((drug,i)=>({
        seq:i+1,day:rxToday(),plan:'p'+i,name:'Truyền · '+drug,drug,category:'Truyền · Dịch',strength:'100 ml',dose:'100 ml',
        drip_rate:20,drop_factor:20,enabled:true,remind:true,recorded_at:'2026-04-01T00:00:00Z',times:[i===4?'11:00':'09:00']
      }));
      db=async(path,{body,method})=>{
        if(path.startsWith('flow_glucose'))return [{...body,updated_at:'2026-01-01T00:00:00Z'}];
        return body.map((r,i)=>({...r,seq:rxRows.length+i+1,recorded_at:new Date().toISOString()}))
      };
      showRole();selectReportDay(rxToday());tab('report')
    }""")
    page.click('#rxList .earlyIV')
    assert page.locator('#rxList .ivPart button:visible').count()==4
    page.locator('.ivPart button').first.click()
    assert '08:30' in dialogs[0] and '09:00' in dialogs[0]
    assert page.evaluate('rxRows.length===5')
    page.locator('.ivPart button').first.click()
    assert page.evaluate("rxRows.at(-1).actual==='08:30' && rxRows.at(-1).slot==='09:00' && rxSlots(rxToday()).filter(s=>s.done).length===1"),errors
    assert page.evaluate("dripEnd(rxRows[0],rxRows.at(-1))===Date.now()+100*60000")
    page.locator('.ivPart button').first.click()
    assert page.evaluate("rxRows.at(-1).outcome==='undo'")
    page.click('#rxList .ivReminder.singleDose .primary')
    assert page.evaluate("rxRows.at(-1).slot==='11:00'")
    page.evaluate("rxRows=[];tab('entry')")
    page.click('#quickGlucose')
    page.fill('#gValue','5,6')
    page.select_option('#gContext',label='Lúc đói')
    page.click('#glucoseForm .primary')
    assert '5,6 mmol/L' in page.inner_text('#gList'),(errors,dialogs)
    assert page.inner_text('#inTotal')=='0'
    assert page.evaluate("vitalRows.length===0 && glucoseRows.length===1")
    page.click('#gList button:first-child')
    page.fill('#gValue','101')
    page.select_option('#gUnit','mg/dL')
    page.click('#glucoseForm .primary')
    assert '101 mg/dL' in page.inner_text('#gList')
    assert page.evaluate("""()=>{ $('rangeFrom').value=$('rangeTo').value=$('day').value;
        const r=rangeData();return r.sugars.length===1&&doctorPages([],r.a,r.b,new Date(),'Test',r).length>=2}""")
    page.evaluate("cloudRole='viewer';render()")
    assert not page.locator('#gList button,#addGlucose:visible,.ivPart button').count()
    page.evaluate("cloudRole='admin';render()")
    page.click('#gList button:last-child')
    assert page.evaluate('glucoseRows.length===0')
    assert not errors,errors
    browser.close()
