"""Check offline export with artificial records. No production data or network."""
from pathlib import Path
from shutil import which
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

with sync_playwright() as pw, TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    page = browser.new_page(viewport={"width":390,"height":844})
    page.set_default_timeout(3500)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("dialog",lambda d:(errors.append(d.message),d.dismiss()))
    page.route("**/*",lambda r:r.fulfill(content_type="text/html",body=Path("index.html").read_bytes()) if r.request.url=="https://preview.invalid/" else r.abort())
    page.goto("https://preview.invalid/")
    page.evaluate("""() => {
      cloudRole='admin';cloudUser={id:'demo',email:'test@example.invalid'};
      $('day').value='2026-01-01';$('start').value='06:00';
      records=[
        {id:'1',kind:'meal',when:'2026-01-01T06:15',route:'Sonde',porridge:120,milk:0,water:30,flush:10,medWater:20,porridgeDensity:80,meds:[{name:'Thuốc mẫu',strength:'Mẫu',dose:'Theo đơn'}]},
        {id:'2',kind:'out',when:'2026-01-01T08:30',outType:'Nước tiểu',outVol:140,appearance:'Vàng nhạt'},
        {id:'3',kind:'iv',when:'2026-01-01T09:30',ivName:'NaCl 0,9%',ivType:'Dịch truyền',actual:100,ivFlush:10},
        {id:'4',kind:'out',when:'2026-01-02T07:00',outType:'Dẫn lưu dưới gan',outVol:20,drainAccountDate:'2026-01-01',note:'Ghi nhận sáng hôm sau'},
        {id:'5',kind:'out',when:'2026-01-02T06:00',outType:'Nước tiểu',outVol:900}
      ];
      patientMetrics={'2026-01-01':{weight_kg:50}};showRole()
    }""")
    assert page.evaluate("selected().length")==4
    page.click("#doctorExport")
    assert page.locator("#doctorDialog").is_hidden()
    assert page.locator("#tools #reportIdentity #patientName").is_visible()
    assert page.locator("#overview #patientName").count()==0
    assert not page.is_checked("#rememberPatient")
    page.fill("#patientName","Nguyễn Thị Minh Anh")
    page.click("#savePatient")
    assert page.locator("#doctorDialog").is_visible(),errors
    assert page.evaluate("localStorage.getItem(patientKey())") is None
    assert page.locator("#doctorPages img").count()==1
    with page.expect_download() as event:
        page.click("#doctorSave")
    file=event.value
    assert file.suggested_filename=="Flow-2026-01-01-0600.pdf"
    pdf=Path(tmp)/"sample.pdf"
    file.save_as(pdf)
    data=pdf.read_bytes()
    assert b"/MediaBox [0 0 595.2756 841.8898]" in data
    assert data.startswith(b"%PDF") and data.endswith(b"%%EOF\n")
    assert data[int(data.split(b"startxref\n")[1].splitlines()[0]):].startswith(b"xref")
    page.click("#doctorClose")
    page.click("#recap summary")
    page.fill("#rangeFrom","2025-12-31")
    page.fill("#rangeTo","2026-01-02")
    page.dispatch_event("#rangeTo","change")
    assert page.evaluate("rangeData().cells.map(r=>r.slice(1,4))")==[
        ["—","—","—"],["290","160","130"],["—","900","—"]]
    assert page.locator("#recapGrid tbody tr").count()==3
    page.evaluate("loadPatient()")
    page.click("#rangeExport")
    assert page.locator("#patientName").is_visible()
    page.fill("#patientName","Nguyễn Thị Minh Anh")
    page.click("#savePatient")
    assert page.locator("#doctorPages img").count()==1
    with page.expect_download() as dl:
        page.click("#doctorSave")
    assert dl.value.suggested_filename=="Flow-2025-12-31_2026-01-02.pdf"
    page.click("#doctorClose")
    page.click('[data-days="30"]')
    assert page.locator("#recapGrid tbody tr").count()==30
    page.click("#rangeExport")
    assert page.locator("#doctorPages img").count()==2
    page.click("#doctorClose")
    page.fill("#rangeFrom","2026-01-02")
    page.dispatch_event("#rangeFrom","change")
    assert page.locator("#rangeExport").is_hidden()
    page.click("#recap summary")
    # A day with eight records used to get a duplicated index and a forced page break.
    page.evaluate("""() => {
      window.originalRows=records;
      const [meal,out]=records;
      records=Array.from({length:8},(_,i)=>({
        ...(i%2?out:meal),id:String(i),when:'2026-01-01T'+String(6+i).padStart(2,'0')+':15'
      }));
      render();
      window.drawn=[];
      const original=CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText=function(...args){
        drawn.push(args[0]);return original.apply(this,args)
      }
    }""")
    page.click("#doctorExport")
    assert page.locator("#doctorPages img").count()==1
    assert page.evaluate("drawn.filter(s=>s.includes('Thuốc mẫu')).length")==4
    assert page.evaluate("drawn.filter(s=>s==='Nước tiểu').length")==4
    page.click("#doctorClose")
    page.evaluate("records=originalRows")
    page.evaluate("""() => {
      records.push({id:'6',kind:'out',when:'2026-01-02T03:00',outType:'Nước tiểu',accuracy:'Chưa đo',note:'Ghi chú dài thử nghiệm '.repeat(430)});
      render()
    }""")
    page.click("#doctorExport")
    assert page.locator("#doctorPages img").count()>=3
    assert page.evaluate("drawn.filter(s=>s==='Nguyễn Thị Minh Anh').length")==1+page.locator("#doctorPages img").count()
    page.click("#doctorClose")
    long_name = "Nguyễn Thị Minh Anh " * 5
    page.click('[data-tab="settings"]')
    page.fill("#patientName",long_name)
    page.check("#rememberPatient")
    page.click("#savePatient")
    page.click('[data-tab="report"]')
    page.click("#doctorExport")
    assert page.evaluate("localStorage.getItem(patientKey())")==long_name.strip()
    page.click("#doctorClose")
    page.evaluate("loadPatient()")
    assert page.input_value("#patientName")==long_name.strip()
    page.click('[data-tab="settings"]')
    page.uncheck("#rememberPatient")
    page.click("#savePatient")
    page.click('[data-tab="report"]')
    assert page.evaluate("localStorage.getItem(patientKey())") is None
    page.click("#doctorExport")
    page.evaluate("gate('logged out')")
    assert page.input_value("#patientName")==""
    assert page.locator("#doctorDialog").is_hidden() and page.evaluate("doctorFile===null")
    page.evaluate("cloudRole='viewer';cloudUser={email:'viewer@example.invalid'};showRole()")
    assert page.locator("#doctorExport").is_hidden()
    page.click('[data-tab="settings"]')
    assert page.locator("#reportIdentity").is_hidden()
    assert not errors,errors
    browser.close()
print("OK: mobile report, time boundaries, drainage, pagination, PDF download, access")
