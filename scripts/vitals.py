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
    assert page.locator("#overview .overview-date,#yesterday,#todayReport,#start:visible").count()==0
    assert page.locator("#weekDays + .metrics").count()==1
    page.evaluate("tab('report')")
    page.click("#fluidToday")
    page.click("#fluidYesterday")
    assert page.input_value("#day")==page.evaluate("shiftDay(local(new Date()).slice(0,10),-1)")
    page.fill("#day","2026-02-01")
    assert page.evaluate("""() => {
      const d={kind:'out',outType:'Dẫn lưu dưới gan',when:'2026-02-02T05:59',outVol:12};
      records=[d,{...d,when:'2026-02-02T06:00'},
        {...d,when:'2026-02-02T08:00',drainAccountDate:'2026-02-01'},
        {...d,outType:'Nước tiểu'}];
      const x=dailyFluid([...selected(),
        {kind:'meal',porridge:10,milk:20,water:30,flush:5,medWater:4},
        {kind:'iv',ivType:'A',ivName:'X',actual:40,ivFlush:5},
        {kind:'iv',ivType:'B',ivName:'X',actual:20,ivFlush:0},
        {...d,accuracy:'Chưa đo'},{kind:'stool'},
        {...d,outType:'Khác',accuracy:'Ước tính'}]);
      records=[];
      return [x.I,x.O,x.estimatedOut,x.unknown,Object.keys(x.ins).length]
    }""")==[134,36,12,1,8]
    page.evaluate("reportDay(-1)")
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
    page.evaluate("$('start').value='07:00'")
    page.dispatch_event("#start","change")
    assert page.inner_text("#vProgress")=="0/2 cữ"

    page.evaluate("tab('entry')")
    page.click("#quickVital")
    assert page.locator("#vitalForm").is_visible()
    page.evaluate("cloudRole='viewer';showRole()")
    assert page.locator("#vButtons").is_hidden()
    assert page.locator("#vitalForm").is_hidden()
    assert not errors,errors
    page.evaluate("""async()=>{
      cloudRole='admin';showRole();reset();tab('entry');
      $('start').value='06:00';manualTime=true;
      $('when').value='2025-01-01T05:59';$('kind').value='out';show();
      $('outVol').value='135';
      await $('form').onsubmit({preventDefault(){}})
    }""")
    assert page.input_value('#day')=='2024-12-31',errors
    assert page.inner_text('#outTotal')=='135'
    assert page.get_attribute('#weekDays [aria-current]','value')=='2024-12-31'
    assert page.evaluate("recordDay({kind:'out',outType:'Dẫn lưu dưới gan',when:'2025-01-01T10:00',drainAccountDate:'2024-12-31'})")=='2024-12-31'
    page.click('#nextWeek')
    assert page.input_value('#day')=='2025-01-07'
    page.click('#prevWeek')
    page.click('#weekDays button:nth-child(3)')
    assert page.input_value('#day')=='2025-01-01'
    page.click('#weekDays button:nth-child(2)')
    assert page.inner_text('#outTotal')=='135'
    for width in (320,390,551,1200):
        page.set_viewport_size({'width':width,'height':840})
        assert page.evaluate("$('weekDays').scrollWidth <= $('weekDays').clientWidth")
        page.evaluate("""()=>{
          for(let el=$('ivEnergyDetails');el;el=el.parentElement)if(el.tagName==='DETAILS')el.open=true;
          renderClinicalEnergy([{kind:'iv',actual:200,ivName:'Morihepamin'},{kind:'iv',actual:250,ivName:'Lipovenoes 10% PLR'}],0,0,0);
          $('ivEnergyDetails').open=true
        }""")
        edges=page.eval_on_selector_all('#ivEnergyRows span,#ivEnergySummary','els=>els.map(e=>e.getBoundingClientRect().right)')
        assert len(edges)==3 and min(edges)>0 and max(edges)-min(edges)<1,edges
    page.evaluate("reportDay(0)")
    assert page.input_value('#day')==page.evaluate('local(new Date()).slice(0,10)')
    assert not errors,errors
    page.set_viewport_size({"width":1900,"height":910})
    page.wait_for_selector('#centerColumn #fluidDetail')
    assert page.evaluate("""()=>{
      const panels=[...document.querySelectorAll("main>section:not([hidden]),#centerColumn>section:not([hidden])")];
      return panels.length===5 && new Set(panels.map(e=>e.getBoundingClientRect().left)).size===3 &&
        document.documentElement.scrollHeight<=innerHeight && panels.every(e=>e.scrollWidth<=e.clientWidth)
    }""")
    browser.close()
print("OK: daily vitals, edit stamps, PDF, viewer, thresholds and trends")
