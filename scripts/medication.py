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
    confirmations=[]
    def handle_dialog(d):
        if d.type=='confirm' and d.message.startswith('Xóa lịch ') and confirmations:
            return d.accept() if confirmations.pop(0) else d.dismiss()
        errors.append(d.message)
        d.dismiss()
    page.on("dialog",handle_dialog)
    page.route("**/*",lambda r: r.fulfill(content_type="text/html",body=Path("index.html").read_bytes())
               if r.request.url=="https://preview.invalid/" else r.abort())
    page.goto("https://preview.invalid/",timeout=15000)
    page.evaluate("""()=>{
      cloudRole='admin';cloudUser={email:'test@example.invalid'};rxLoaded=true;
      db=async(path,{body})=>[body].flat().map((r,i)=>({...r,seq:rxRows.length+i+1,actor:cloudUser.email}));
      showRole();selectReportDay(rxToday());tab('settings')
    }""")
    page.click('#rxSettings summary')
    page.evaluate("""()=>{
      const med={group:'Khác',name:'Thuốc A',strength:'10 mg',dose:'1 viên'};
      records=[{when:'2026-01-01T09:00',meds:[med,med,{...med,dose:'2'}]}]
    }""")
    page.click('#rxAdd')
    page.select_option('.rxGroup','Tiết niệu')
    for drug, amount in [('Domitazol','25 mg'), ('Midasol','20 mg')]:
        page.select_option('.rxDrug',drug)
        assert 'Xanh methylen '+amount in page.inner_text('.rxStrength')
    page.select_option('.rxGroup','Tim mạch')
    assert 'Betaloc ZOK' in page.inner_text('.rxDrug') and 'Creon' not in page.inner_text('.rxDrug')
    page.select_option('.rxDrug','Betaloc ZOK')
    page.select_option('.rxStrength','50 mg')
    page.select_option('.rxGroup','Khác')
    page.select_option('.rxDrug','Thuốc A')
    assert page.input_value('.rxStrength')=='10 mg'
    page.fill('.rxDose','1')
    page.evaluate("records=[];renderRx()")
    page.evaluate("setClocks([['00','00'],['19','00']])")
    page.click('#rxForm .primary')
    page.wait_for_selector('#rxForm',state='hidden')
    page.evaluate("tab('report')")
    page.locator('#rxList .primary').first.click()
    assert '1/2' in page.inner_text('#rxCount')
    assert 'test@example.invalid' not in page.inner_text('#rxList')
    assert page.locator('#rxAudit,#rxHistory').count()==0
    assert page.evaluate("rxRows.some(r=>r.outcome==='taken'&&r.actor==='test@example.invalid')")
    assert not page.locator('.doseTime').first.evaluate('e=>e.open')
    page.locator('.doseTime summary').first.click()
    page.locator('#rxList button').first.click()
    page.fill('#rxTime','00:00')
    page.click('#rxEdit .primary')
    assert 'Đã uống 00:00' in page.inner_text('#rxList')
    page.evaluate("tab('settings')")
    page.locator('#rxPlans button[aria-label^="Sửa lịch"]').first.click()
    page.fill('.rxDose','2')
    page.click('#rxForm .primary')
    assert page.evaluate("""()=>[rxSlots(rxToday())[0].p.dose,
      rxSlots(shiftDay(rxToday(),1))[0].p.dose,rxRows.length]""")==['1','2',4]
    page.click('#rxCombo')
    page.fill('#rxComboName','Buổi sáng')
    page.select_option('.rxGroup','Tim mạch')
    page.select_option('.rxDrug','Betaloc ZOK')
    page.select_option('.rxStrength','25 mg')
    page.fill('.rxDose','1')
    page.click('#rxMore')
    page.locator('.rxGroup').last.select_option('Men tụy')
    page.locator('.rxDrug').last.select_option('Creon')
    page.locator('.rxStrength').last.select_option(index=1)
    page.locator('.rxDose').last.fill('1')
    page.evaluate("setClocks([['00','00']])")
    page.click('#rxForm .primary')
    assert 'Buổi sáng' in page.inner_text('#rxPlans')
    page.evaluate("tab('report')")
    assert 'Buổi sáng' in page.inner_text('#rxList')
    page.evaluate('''()=>{
      const extra=rxRows.filter(r=>r.combo_id).map((r,i)=>({...r,plan:'extra'+i,seq:100+i,combo_id:'zz-extra',combo_name:'Khác'}));
      rxRows.push(...extra);renderRx()
    }''')
    assert page.locator('#rxList time').count()==4
    assert page.locator('#rxList .doseTime summary').filter(has_text='Buổi sáng').count()==1
    assert page.locator('#rxList .doseTime summary').filter(has_text='Khác').count()==1
    assert page.get_by_text('Đã uống combo',exact=False).count()==2
    page.get_by_text('Đã uống combo',exact=False).first.click()
    assert '3/6' in page.inner_text('#rxCount')
    page.get_by_role('button',name='Bỏ qua combo',exact=True).click()
    page.click('#skipComboDialog button[type=button]')
    page.get_by_role('button',name='Bỏ qua combo',exact=True).click()
    page.fill('#skipComboDialog input','   ')
    page.click('#skipComboDialog button[type=submit]')
    assert page.is_visible('#skipComboDialog')
    page.fill('#skipComboDialog input','Đổi cữ')
    page.click('#skipComboDialog button[type=submit]')
    assert page.evaluate("rxRows.filter(r=>r.reason==='Đổi cữ').length===2&&rxRows.filter(r=>r.reason==='Đổi cữ').every(r=>r.outcome==='skip'&&r.reason==='Đổi cữ'&&r.plan.startsWith('extra'))")
    assert not page.get_by_role('button',name='Bỏ qua combo',exact=True).count()
    page.evaluate("rxRows=rxRows.filter(r=>r.reason!=='Đổi cữ')")
    page.evaluate("rxRows=rxRows.filter(r=>r.combo_id!=='zz-extra');renderRx()")
    assert '3/4' in page.inner_text('#rxCount')
    page.evaluate("tab('settings')")
    page.locator('#rxPlans button[aria-label*="Sửa lịch Buổi sáng"]').first.click()
    assert page.locator('.rxCard').count()==2
    page.locator('.rxCard summary').first.click()
    page.locator('.rxCard button').first.click()
    page.fill('#rxComboName','Combo mới')
    page.click('#rxForm .primary')
    assert page.evaluate("rxSlots(rxToday()).filter(s=>s.p.combo_name==='Buổi sáng').length")==2
    assert page.evaluate("rxSlots(shiftDay(rxToday(),1)).filter(s=>s.p.combo_name==='Combo mới').length")==1
    confirmations.extend([False,True,True])
    delete_combo=page.get_by_role('button',name='Xóa lịch Combo mới',exact=True)
    delete_combo.click()
    assert delete_combo.count()==1
    delete_combo.click()
    assert delete_combo.count()==0
    assert page.evaluate("rxSlots(rxToday()).filter(s=>s.p.combo_name==='Buổi sáng'&&s.done).length")==2
    assert not page.evaluate("rxSlots(shiftDay(rxToday(),1)).some(s=>s.p.combo_name)")
    page.evaluate('''()=>{
      for(const id of ['iv1','iv2'])rxRows.push({seq:rxRows.length+1,plan:id,day:rxToday(),name:id,drug:id,
        category:'Truyền · Test',enabled:true,recorded_at:'2025-01-01T00:00:00Z',times:['06:00']});
      renderRx()
    }''')
    page.get_by_role('button',name='Xóa lịch truyền',exact=True).click()
    assert not page.evaluate('rxSlots(rxToday()).some(s=>infusion(s.p))')
    assert page.evaluate('rxRows.slice(-2).every(r=>r.detached&&!r.enabled&&!r.remind)')
    assert not confirmations
    page.evaluate("cloudRole='viewer';showRole()")
    assert not page.locator('#rxList button').count()
    page.evaluate("""()=>{
      const day=rxToday();
      rxRows=Array.from({length:6},(_,i)=>({
        day,seq:i+1,plan:'plan'+i,name:'Test '+i,dose:'1',enabled:true,
        times:i<3?['06:00','09:00','09:00','16:00']:i===3?['06:00','16:00']:['06:00'],
        with_meal:i<4,combo_id:i<3?'meal':i===3?'other':'heart',
        combo_name:i<3?'Kèm với cháo':i===3?'Khác':'Tim mạch'
      }));
      rxRows.push({seq:7,day,plan:'plan0',revision:1,slot:'06:00',actual:'09:03',outcome:'taken'});
      selectReportDay(day);
      const mealRows=[...document.querySelectorAll('#rxList .doseTime')].filter(row=>row.querySelector('summary').textContent.includes('Kèm với cháo'));
      if(mealRows.length!==3||mealRows.some(row=>row.querySelectorAll('.rxRow').length!==3))throw Error('duplicate meal rows');
      if(rxSlots(day).length!==13||$('rxList').textContent.includes('Thuốc uống'))throw Error('incorrect grouping');
      let warning='';
      window.confirm=msg=>{warning=msg;return false};
      const next=rxSlots(day).filter(s=>s.slot==='09:00');
      if(confirmOralTime(next,'09:30',false)||!warning.includes('09:03'))throw Error('missing warning');
    }""")
    assert page.inner_text('#inTotal')=='0'
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.evaluate('''()=>{
      const day='2025-03-02';rxRows=[];
      for(let i=0;i<3;i++){
        const p={seq:i+1,plan:'p'+i,day,name:'Test '+i,dose:'1',enabled:true,with_meal:true,
          combo_id:'a',combo_name:'Morning',times:['06:00','09:00']};
        rxRows.push(p);
        for(const slot of p.times)rxRows.push({seq:10+rxRows.length,day,slot,plan:p.plan,revision:p.seq,
          outcome:slot==='09:00'&&i===1?'skip':'taken',reason:'Test',actual:i?'06:15':'06:10'})
      }
      rxRows.push({seq:40,plan:'iv',day,name:'IV',category:'Truyền · Test',enabled:true,times:['06:00']});
      selectReportDay(day)
    }''')
    assert page.locator('.doseTime').count()==2
    assert page.locator('.ivReminder').count()==1
    assert '06:10–06:15' in page.inner_text('#rxList')
    assert 'Bỏ 1 liều' in page.inner_text('#rxList')
    page.locator('.doseTime summary').first.click()
    page.evaluate('renderRx()')
    assert page.locator('.doseTime[open] .rxRow').count()==3
    assert page.inner_text('#rxList').count('Kèm bữa ăn')==1
    assert not page.locator('#rxList button').count()
    page.evaluate("""()=>{
      const day=rxToday();
      rxRows=Array.from({length:6},(_,i)=>({
        day,seq:i+1,plan:'plan'+i,name:'Test '+i,dose:'1',enabled:true,
        times:i<3?['06:00','09:00','09:00','16:00']:i===3?['06:00','16:00']:['06:00'],
        with_meal:i<4,combo_id:i<3?'meal':i===3?'other':'heart',
        combo_name:i<3?'Kèm với cháo':i===3?'Khác':'Tim mạch'
      }));
      rxRows.push({seq:7,day,plan:'plan0',revision:1,slot:'06:00',actual:'09:03',outcome:'taken'});
      selectReportDay(day);
      const mealRows=[...document.querySelectorAll('#rxList .doseTime')].filter(row=>row.querySelector('summary').textContent.includes('Kèm với cháo'));
      if(mealRows.length!==3||mealRows.some(row=>row.querySelectorAll('.rxRow').length!==3))throw Error('duplicate meal rows');
      if(rxSlots(day).length!==13||$('rxList').textContent.includes('Thuốc uống'))throw Error('incorrect grouping');
      let warning='';
      window.confirm=msg=>{warning=msg;return false};
      const next=rxSlots(day).filter(s=>s.slot==='09:00');
      if(confirmOralTime(next,'09:30',false)||!warning.includes('09:03'))throw Error('missing warning');
    }""")
    assert not errors,errors
    print('OK: schedule, confirmation, corrected time, dose history, viewer, fluid isolation')
