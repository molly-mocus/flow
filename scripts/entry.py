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
      const day=rxToday();
      records=[{id:'old',when:'2024-01-01T08:00',kind:'meal',porridge:215,milk:0,water:9,
        flush:5,medWater:20,meds:[{group:'Khác',name:'Test',strength:'1 mg',dose:'1'}]}];
      rxRows=[{seq:1,day,plan:'a',name:'A',dose:'1',enabled:true,slot:'',times:['00:00']}];
      db=async(path,{body})=>body.map((r,i)=>({...r,seq:2+i,actor:cloudUser.email}));
      cloudWrite=async r=>{window.saved=r;return true};
      showRole();selectReportDay('2024-01-01');tab('entry')
    }""")
    assert not page.locator('#newMeal,#newMilk').count()
    page.fill('#water','30')
    page.fill('#flush','10')
    page.fill('#medWater','5')
    page.click('#quickPorridge')
    assert page.input_value('#porridge')=='215'
    assert not page.locator('#meds>*').count()
    assert '260 ml' in page.inner_text('#entryTotal')
    for width in (320,375,390):
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate("""()=>['quickPorridge','quickMilk','editor','meal'].every(id=>{
          const el=$(id),r=el.getBoundingClientRect();
          return el.scrollWidth<=el.clientWidth+1&&r.right<=innerWidth&&r.left>=0
        })"""),width
    page.click('#dailyMeds > summary')
    page.click('#entryRxSlot #rxList .primary')
    assert '1/1' in page.inner_text('#rxCount')
    assert page.input_value('#water')=='30'
    page.click('#dailyMeds > summary')
    page.wait_for_selector('#overview #rxBox',state='attached')
    assert page.input_value('#day')=='2024-01-01'
    page.click('#changeTime')
    page.fill('#manualDate','2024-01-02')
    page.click('#quickMilk')
    assert page.input_value('#porridge')=='215'
    page.select_option('#peptamenChoice','6')
    page.click('.entry-save .primary')
    assert page.evaluate("()=>[amount(saved),saved.meds.length,saved.when.slice(0,10)]")==[510,0,'2024-01-02']
    page.evaluate("load(saved)")
    assert page.input_value('#medWater')=='5'
    assert page.is_visible('#cancel')
    page.click('#cancel')
    page.evaluate('''()=>{
      records.push({kind:'iv',ivType:'Dịch duy trì / điện giải',ivName:'Muối Kabi',ivSize:'500'});
      rxRows.push({seq:12,plan:'iv0',category:'Truyền · Dịch duy trì / điện giải',drug:'Ringer Kabi',
        day:rxToday(),times:['06:00'],strength:'500 ml',dose:'500 ml',enabled:false});
      syncIV('Muối Kabi')
    }''')
    assert page.input_value('#ivName')=='Muối Kabi'
    page.evaluate('syncIV()')
    page.click('[data-kind=iv]')
    assert 'Kabi' not in page.text_content('#ivChoice')
    for drug in ('NaCl 0,9%','Ringer Lactate'):
        page.select_option('#ivChoice',label=drug)
        assert page.input_value('#ivName')==drug
        assert page.input_value('#ivSize')==''
        assert page.locator('#ivSize option[value="500"]').count()==1
    page.select_option('#ivChoice',label='Ringer Lactate')
    page.fill('#actual','50')
    page.click('#ivExtra summary')
    page.fill('#ivFlush','5')
    assert '55 ml' in page.inner_text('#entryTotal')
    page.click('[data-kind=out]')
    page.select_option('#outType','Dẫn lưu dưới gan')
    page.fill('#outVol','70')
    assert page.is_visible('#drainAccountDay')
    assert '70 ml' in page.inner_text('#entryTotal')
    page.click('[data-kind=stool]')
    assert page.is_hidden('#entryTotal') and page.is_visible('.entry-save .primary')
    page.evaluate("tab('settings')")
    page.click('#rxSettings summary')
    page.click('#rxInfuse')
    fields=page.locator('#rxItems .rxCard select')
    fields.nth(0).select_option('Dịch duy trì / điện giải')
    assert 'Kabi' not in fields.nth(1).text_content()
    for drug in ('NaCl 0,9%','Ringer Lactate'):
        fields.nth(1).select_option(drug)
        assert fields.nth(2).input_value()==''
        fields.nth(2).select_option('500')
        assert page.evaluate("$('rxItems').firstChild.read().drug")==drug
    assert not errors,errors
    print('OK: mobile entry, separate medication log, time, totals and edit')
