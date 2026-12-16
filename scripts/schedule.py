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
    page.evaluate("tab('settings')")
    page.click("#mealSettings summary")
    page.fill("#mealTimes input","08:00")
    page.click("#saveMealTimes")
    page.evaluate("""()=>{
      tab('report');$('day').value='2026-02-01';$('start').value='00:00';
      records=[{kind:'meal',when:'2026-02-01T08:12',porridge:200,meds:[],accuracy:'Đo thực tế'}];
      rxLoaded=true;
      rxRows=[{seq:1,plan:'p',name:'Thuốc thử',day:'2026-01-01',times:[],enabled:false},
        {seq:2,plan:'p',day:'2026-02-01',slot:'07:00',actual:'07:32',revision:1,outcome:'taken'}];
      render()
    }""")
    assert not page.locator('#entries .journal-note').count()
    page.evaluate("records[0].note='  <b>Ghi chú</b>\\nDòng hai  ';render()")
    note=page.locator('#entries summary .journal-note')
    assert note.is_visible() and note.inner_text()=='<b>Ghi chú</b>\nDòng hai'
    page.click('#entries summary')
    assert page.inner_text('#entries').count('Dòng hai')==1
    page.evaluate("records[0].note='   ';render()")
    assert not note.count()
    assert '1/1' in page.inner_text('#mealProgress')
    assert 'Cữ 08:00' in page.inner_text('#entries')
    assert '07:32' in page.inner_text('.doseEntry')
    assert page.inner_text('#inTotal')=='200'
    page.evaluate("""()=>{$('journalWindow').value='custom';$('journalFrom').value='08:00';$('journalTo').value='09:00';render()}""")
    assert not page.locator('.doseEntry').count()
    page.evaluate("""()=>{$('journalWindow').value='all';rxRows.push({...rxRows[1],seq:3,outcome:'undo'});render()}""")
    assert not page.locator('.doseEntry').count()
    page.evaluate("""()=>{
      rxRows[0].with_meal=true;
      rxRows[1].actual='08:11';
      rxRows=[rxRows[0],rxRows[1],...['b','c'].map((plan,i)=>({...rxRows[1],plan,seq:i+4}))];
      render()
    }""")
    assert page.inner_text('.meal-dose-count')=='+3 thuốc'
    assert page.locator('#entries .timeline-entry').count()==1
    page.click('#entries summary')
    assert page.inner_text('#entries').count('Đã uống 08:11')==3
    assert page.inner_text('#inTotal')=='200'
    page.evaluate("""()=>{records=[];render()}""")
    assert '3 thuốc kèm bữa' in page.inner_text('#entries')
    page.evaluate("""()=>{
      const plan={...rxRows[0],combo_id:'abc',combo_name:'Tim mạch sáng',with_meal:false};
      const log=rxRows[1];
      rxRows=[plan,{...plan,seq:2,plan:'q',name:'Thuốc B'},
        {...log,seq:3},{...log,seq:4,plan:'q',revision:2,actual:'08:13'}];
      render()
    }""")
    assert page.locator('#entries .timeline-entry').count()==1
    assert 'Tim mạch sáng' in page.inner_text('#entries')
    assert 'Đã uống 2 thuốc' in page.inner_text('#entries')
    page.click('#entries summary')
    assert all(t in page.inner_text('#entries') for t in ['08:11','08:13','Thuốc B'])
    page.evaluate("rxRows[3].slot='08:00';render()")
    assert page.locator('#entries .timeline-entry').count()==2
    assert not errors, errors
    browser.close()
print('OK: meal schedule, medication timeline, filters, undo and volume')
