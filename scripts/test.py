"""Exercise the real HTML with all remote calls intercepted."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

html = Path("index.html").read_bytes()
assert b"sb_secret_" not in html and b"service_role" not in html
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    for host, prod in [("preview.vercel.app", False), ("fluid-tracker-xi.vercel.app.evil.invalid", False),
                       ("fluid-tracker-xi.vercel.app", True), ("fluid-tracker-molly-mocus-projects.vercel.app", True)]:
        url = "https://" + host + "/"
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors, calls = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def intercept(route):
            if route.request.url == url:
                route.fulfill(content_type="text/html", body=html)
            else:
                calls.append(route.request.url.split("?")[0])
                route.abort()

        page.route("**/*", intercept)
        page.goto(url)
        page.locator("#authGate").wait_for(timeout=5000)
        assert page.title() == "Flow" and page.locator("#appMain").is_hidden()
        assert page.locator("#googleLogin").is_enabled() == prod
        assert page.evaluate("production") == prod
        assert page.evaluate("SB") == ("https://wqbunsdmvloaeflaeovq.supabase.co" if prod else "https://offline.invalid")
        assert page.evaluate("""() => [
          amount({kind:'meal',porridge:20,milk:30,water:10,flush:5,medWater:5}),
          amount({kind:'iv',actual:50,ivFlush:5}),
          amount({kind:'out',outVol:60}),
          amount({kind:'out',accuracy:'Chưa đo'}),
          amount({kind:'stool'}),
          validImport({kind:'out',id:'x',when:'2026-01-01',outVol:-1})
        ]""") == [70, 55, 60, None, None, False]
        assert not errors and not calls, (errors, calls)
        if not prod:
            page.evaluate("""async()=>{
 cloudRole='admin';cloudUser={id:'drip-test'};rxLoaded=true;records=[];
 const date=rxToday();
 const oldRecipe={rice:50,pork:250,potato:350,mung:50,oil:22.5,water:1200,loss:3,yield:1100};
 $('day').value=date;nutritionBatches={[date]:oldRecipe};batchDraftDay='';renderBatch();
 const closeTo=(a,b)=>{if(Math.abs(a-b)>.00001||!Number.isFinite(a))throw Error(a+' differs from '+b)};
 const energy=()=>batchCalc(batchInput()).kcal;
 closeTo(energy(),1051.545);
 function addFood(index,grams){
   $('pickIngredient').selectedIndex=index;$('addIngredient').click();
   const row=$('ingredients').lastElementChild;
   if(batchValid(batchInput()))throw Error('blank accepted');
   row.grams.value=grams;return row
 }
 const carrot=addFood(4,100),egg=addFood(5,50);
 closeTo(energy(),1051.545+112.5*.97);
 closeTo(batchCalc(batchInput()).protein,batchCalc(oldRecipe).protein+(.93+6.28)*.97);
 carrot.querySelector('button').click();
 closeTo(energy(),1051.545+71.5*.97);
 const custom=addFood(6,80);
 [...custom.querySelectorAll('input')].forEach((field,i)=>field.value=['Test',80,100,6,2,10][i]);
 const savedRecipe=JSON.parse(JSON.stringify(batchInput()));
 if(!batchValid(savedRecipe))throw Error('invalid custom food');
 nutritionBatches[date]=savedRecipe;
 $('day').value=shiftDay(date,1);$('copyBatchPrev').click();
 closeTo(energy(),1051.545+(71.5+80)*.97);
 if($('pickIngredient').options.length!==8)throw Error('custom food not reusable');
 $('day').value=date;
 patientMetrics={[date]:{weight_kg:50,weight_time:'18:00:00'}};
 $('metricsDay').value=date;metricsDraftDay='';renderMetrics();
 if($('weightTime').value!=='18:00'||!$('metricsHistory').textContent.includes('18:00'))throw Error('weigh-in time');
 $('metricsDay').value=shiftDay(date,1);renderMetrics();
 if($('weightTime').value)throw Error('time copied to next day');
 const now=Math.floor(Date.now()/60000)*60000;
 const p={seq:1,plan:'t',category:'Truyền · Test',drug:'Test',strength:'500 ml',dose:'500 ml',drip_rate:50,drop_factor:20,day:rxToday(),enabled:true,times:['00:00']};
 const log={seq:2,revision:1,plan:'t',slot:'00:00',day:rxToday(),outcome:'taken',actual:'00:00',recorded_at:new Date(now-100*60000).toISOString()};
 rxRows=[p,log];
 const assert=(v,msg)=>{if(!v)throw Error(msg)};
 const s={p,log,done:true,day:log.day,slot:log.slot,late:1};
 const open=()=>{const row=infusionReminder([s],true,new Set());row.querySelector('.doseInfo button:not(.pauseToggle)').click();return $('dripEditor')};
 const save=d=>d.querySelector('button.primary').onclick();
 const existingDb=db,shared=[];
 db=async(path,opts)=>path==='flow_drip'?(shared.push(...opts.body),opts.body):
   path.startsWith('flow_drip?')?shared:[p,{...log,drip:undefined}];
 assert(dripEnd(p,log)===now+100*60000,'base');
 let d=open(),mode=d.querySelector('select');mode.value='progress';mode.onchange();
 d.querySelector('input[type=number]').value=300;await save(d);
 assert(dripEnd(p,log)===now+150*60000,'progress');
 d.remove();d=open();
 const t=d.querySelector('input'),v=t.value;t.value='2099-01-01T01:00';await save(d);assert(d.open,'future');
 t.value=v;await save(d);assert(!dripEnd(p,log)&&dripLabel(s).includes('100 phút'),'finish');
 const remote=await readRx();
 assert(dripObservation(remote[1]).left===0&&remote[1].drip.version===2,'second device');
 db=existingDb;
 const pausedLog={...log,drip:{paused_at:now,paused_ms:0,observed_at:now,remaining:300}};
 const pausedSlot={...s,log:pausedLog};
 assert(!dripEnd(p,pausedLog)&&dripLabel(pausedSlot).includes('Tạm dừng'),'paused clock');
 const pausedRow=infusionReminder([pausedSlot],true,new Set());
 assert(pausedRow.querySelector('.pauseToggle').textContent==='Truyền tiếp','resume control');
 const resumed={...log,drip:{paused_ms:1200000,observed_at:now,remaining:300,sample_pause_ms:0}};
 assert(dripEnd(p,resumed)===now+170*60000,'pause after volume check');
 resumed.drip.observed_at+=1200000;resumed.drip.sample_pause_ms=1200000;
 assert(dripEnd(p,resumed)===now+170*60000,'volume check after pause');
 assert(dripEnd(p,{...log,drip:{paused_ms:1800000}})===now+130*60000,'multiple pauses');
 assert(!infusionReminder([pausedSlot],false,new Set()).querySelector('.pauseToggle'),'viewer');
 const next={...log,drip:undefined,seq:3,recorded_at:new Date(now+60000).toISOString(),day:'2099-01-01'};
 assert(dripPrediction(p,next).source,'learn');
 assert(!dripPrediction({...p,drip_rate:40},next).source,'rate');
 rxRows.push({...log,seq:4,outcome:'undo'});
 assert(!dripPrediction(p,next).source,'undo');
 const midnight={...log,drip:undefined,seq:5,recorded_at:'2026-01-01T23:00:00+07:00'};
 assert(endClock(dripEnd(p,midnight))==='2026-01-02 02:20','midnight');
 localStorage.removeItem(dripKey(log))
 const seen=new Set();
 for(const group of Object.values(catalog))for(const [drug,strengths] of Object.entries(group))for(const strength of strengths)
 for(const unit of ['viên','gói','ống','ml']){
   const pack=stockPack({drug,strength},unit);if(pack.slug)seen.add(pack.slug)
 }
 for(const [drug,[,refs]] of infusionFacts)for(const volume of Object.keys(refs)){
   const pack=stockPack({drug,strength:volume+' ml',category:'Truyền · Test'},'ml');if(pack.slug)seen.add(pack.slug)
 }
 if(seen.size!==25)throw Error([...stockProducts.keys()].filter(k=>!seen.has(k)).join(','));
 for(const [strength,n] of [['25 mg',1],['50 mg',2],['100 mg',undefined]]){
   if(stockPack({drug:'Betaloc ZOK',strength},'viên').perBox!==n)throw Error(strength)
 }
 const creon46=stockPack({drug:'Creon',strength:'25.000 đơn vị lipase'},'viên');
 assert(creon46.name==='vỉ'&&creon46.size===10&&creon46.perBox===2,'Creon 25000 pack');
 const nebCard=addRxItem(),pick43=(cls,v)=>{
   const el=nebCard.querySelector(cls);el.value=v;el.onchange()
 };
 pick43('.rxGroup','Hô hấp');
 pick43('.rxDrug','Visamol khí dung');
 assert(nebCard.querySelector('.rxOther').required&&!nebCard.read().strength,'no assumed strength');
 pick43('.rxDrug','Ventolin khí dung');pick43('.rxStrength','2,5 mg/2,5 ml');
 nebCard.querySelector('.rxDose').value='1';
 assert(nebCard.read().dose==='1 ống'&&!nebCard.read().with_meal&&takenLabel(nebCard.read())==='Đã khí dung','nebulizer');
 nebCard.remove();
 const salt={...p,drug:'NaCl 0,9%',category:'Truyền · Dịch duy trì / điện giải',name:'Truyền · NaCl 0,9%',times:['07:00']};
 rxRows=[];records=[];
 beginRx([salt],false,true,true);
 const qty=document.querySelector('#rxItems .ivQty');
 assert(qty.value==='1','default quantity');
 qty.nextElementSibling.click();assert(qty.value==='2','increase quantity');setClocks([['07','00']]);
 let rows;
 let message='';
 window.confirm=text=>{message=text;return false};
 $('rxForm').onsubmit({preventDefault(){}});
 assert(!rows&&message.includes('2 chai/ngày'),'cancel duplicate confirmation');
 window.confirm=()=>true;
 saveRx=batch=>{rows=batch};
 $('rxForm').onsubmit({preventDefault(){}});
 assert(rows?.length===2&&rows[0].plan!==rows[1].plan,'two bottles '+$('rxFeedback').textContent);
 assert(rows[0].drug===rows[1].drug&&rows[1].name.endsWith('Chai 2/2'),'labels');
 rxRows=rows.map((r,i)=>({...r,seq:i+1,recorded_at:new Date(now).toISOString()}));
 beginRx(rxRows,false,false,true);
 assert(document.querySelectorAll('#rxItems .ivQty').length===1&&document.querySelector('#rxItems .ivQty').value==='2','reopen two');
 rxRows.push({...log,plan:rows[0].plan,slot:'07:00',seq:3});
 const slots=rxSlots(rxToday());
 assert(stockUsage(rxToday())[0].used===500,'only one bottle deducted');
 tab('stock');
 assert($('stockBody').textContent.includes('Chưa nhập'),'no mock balance');
 const keyStock=stockKey();
 const respiratory44=()=>stockUsage(rxToday()).filter(m=>m.type==='Hô hấp');
 assert(respiratory44().length===4&&respiratory44().every(m=>m.used===0),'respiratory catalog without plans');
 assert($('whSide').textContent.includes('Hô hấp')&&$('stockBody').textContent.includes('Ventolin khí dung'),'respiratory filter');
 $('whSearch').value='Salbutamol khí dung';renderStock(true);
 $('stockBody').querySelector('.editStock').click();
 const f44=$('whDialog').querySelector('form');
 f44.querySelector('input:not([type])').value='Test strength';
 f44.querySelector('input[type=number]').value=8;f44.requestSubmit();
 assert(rxCatalog().some(m=>m.drug==='Salbutamol khí dung'&&m.strength==='Test strength'),'inventory to settings');
 const original44=rxRows;
 rxRows=[...rxRows,{...rows[0],plan:'neb44',seq:441,category:'Hô hấp',drug:'Salbutamol khí dung',strength:'Test strength',dose:'1 ống'},
   {...log,plan:'neb44',revision:441,seq:442}];
 renderStock(true);
 assert(respiratory44().length===4&&$('stockBody').querySelector('.whBalance').textContent==='7','single shared deduction');
 rxRows=original44;localStorage.removeItem(keyStock+'-levels');
 $('whSearch').value='NaCl';renderStock(true);
 $('stockBody').querySelector('.editStock').click();
 const counts=$('whDialog').querySelectorAll('input');
 const base39=$('whDialog').querySelector('select');
 base39.selectedIndex=1;base39.onchange();counts[0].value=1;counts[1].value=500;
 $('whDialog').querySelector('form').requestSubmit();
 assert(!$('whBadge').hidden&&$('whBadge').textContent==='1','stock threshold inclusive');
 openStockView('all');
 assert(!$('stockBody').textContent.includes('Ngưỡng'),'omit threshold from inventory');
 assert($('stockBody').querySelector('thead th').textContent.startsWith('Cần mua · Dịch truyền'),'low IV first across categories');
 assert($('stockBody').querySelectorAll('tbody tr').length===stockUsage(rxToday()).length,'no duplicate items');
 $('whSearch').value='Ventolin';renderStock();
 $('whStats').querySelector('[data-view=buy]').click();
 assert($('stockBody').querySelectorAll('tbody tr').length===1&&$('stockBody').textContent.includes('NaCl'),'summary clears stale search');
 $('whStats').querySelector('[data-view=empty]').click();
 assert(!$('stockBody').querySelector('tr'),'unknown stock is not empty');
 $('whStats').querySelector('[data-view=all]').click();
 localStorage.removeItem(keyStock+'-levels');renderStock(true);
 assert($('whBadge').hidden,'no simulated alerts');$('whSearch').value='';
 const previousRows=rxRows;
 const tablet={...rows[0],plan:'tablet',seq:77,drug:'Betaloc ZOK',strength:'25 mg',category:'Tim mạch',dose:'1'};
 rxRows=[tablet,{...tablet,plan:'other',seq:78,drug:'Other',dose:'theo đơn'}];
 renderStock(true);
 assert(stockUsage(rxToday()).some(m=>m.unit==='viên'&&m.pack.size===14),'tablet packaging');
 assert($('stockBody').querySelectorAll('.editStock').length===6,'all rows editable');
 const branch39=$('whSide').querySelector('details');
 assert(branch39?.dataset.group==='Thuốc','medicine hierarchy');
 branch39.querySelector('button').click();assert($('whGroup').value==='Thuốc','parent group');
 $('whSide').querySelector('button').click();
 $('whSearch').value='Betaloc';renderStock(true);
 $('stockBody').querySelector('.editStock').click();
 assert($('whDialog').querySelectorAll('.whPair input').length===1,'only one quantity by default');
 $('whDialog').querySelector('.addUnit').click();$('whDialog').querySelector('.addUnit').click();
 const units39=$('whDialog').querySelectorAll('.whPair input');
 const limits42=$('whDialog').querySelectorAll('.limitRow');
 limits42[0].querySelector('select').value='vỉ';limits42[0].querySelector('input').value=1;
 limits42[1].querySelector('select').value='hộp';limits42[1].querySelector('input').value=2;
 units39[0].value=3;units39[1].value=1;units39[2].value=2;
 $('whDialog').querySelector('form').requestSubmit();
 assert($('stockBody').querySelector('.whBalance').textContent==='45','2 boxes 1 strip 3 tablets');
 const kept42=Object.values(stockSettings(keyStock))[0];
 assert(kept42.min===14&&kept42.target===28,'independent units');
 $('stockBody').querySelector('.editStock').click();
 assert($('whDialog').querySelector('.limitRow select').value==='vỉ'&&$('whDialog').querySelector('.limitRow input').value==='1','reopen threshold');
 $('whDialog').close();
 rxRows.push({...tablet,plan:'hizyme',seq:79,drug:'HIZYME',strength:'3 g/gói'});
 $('whSearch').value='HIZYME';renderStock(true);
 $('stockBody').querySelector('.editStock').click();
 $('whDialog').querySelector('.addUnit').click();
 const packets39=$('whDialog').querySelectorAll('input');
 packets39[0].value=3;packets39[1].value=2;
 $('whDialog').querySelector('form').requestSubmit();
 assert($('stockBody').querySelector('.whBalance').textContent==='63','2 boxes 3 packets');
 $('whSearch').value='Other';renderStock(true);
 $('stockBody').querySelector('.editStock').click();
 const formOther=$('whDialog').querySelector('form');
 formOther.querySelector('select').value='lọ';
 formOther.querySelector('input').value=7;formOther.requestSubmit();
 assert($('stockBody').querySelector('.whBalance').textContent==='7','manual count');
 $('stockBody').querySelector('.editStock').click();
 assert($('whDialog').querySelector('select').value==='lọ','manual unit saved');
 $('whDialog').close();$('whSearch').value='';rxRows=previousRows;
 localStorage.removeItem(keyStock+'-levels');renderStock(true);
 localStorage.setItem(keyStock,JSON.stringify([{name:'Gạc',unit:'miếng',count:7,min:2}]));
 renderStock();
 assert($('stockBody').textContent.includes('Đầu 7'),'legacy balance');
 $('whAdd').click();
 const popup=$('whDialog');
 [...popup.querySelectorAll('button')].find(b=>b.textContent==='Khăn giấy').click();
 const fields=popup.querySelectorAll('input');
 fields[2].value=3;fields[3].value=2;fields[4].value=8;
 popup.querySelector('form').requestSubmit();
 const tissue=()=>stockItems(localStorage.getItem(keyStock)).find(r=>r.name==='Khăn giấy');
 const tools43=$('stockBody').querySelector('.stockTools');
 tools43.querySelector('.opAdd').click();
 assert(popup.open&&tissue().count===3,'open intake without changing count');popup.close();
 tools43.lastChild.click();assert(popup.textContent.includes('Kiểm kê'),'more actions');popup.close();
 assert(tissue().group==='Đồ sinh hoạt','household item');
 assert($('stockBody').querySelector('thead th').textContent==='Đồ sinh hoạt · 1'&&!$('stockBody').querySelector('h3'),'category in header');
 whForm(tissue(),localStorage.getItem(keyStock),'Đã dùng');
 const amt=popup.querySelector('input');
 amt.value=4;popup.querySelector('form').requestSubmit();
 assert(tissue().count===3&&popup.open,'negative stock rejected');
 amt.value=1;popup.querySelector('form').requestSubmit();
 document.querySelector('[data-mode=buy]').click();
 assert($('stockBody').querySelector('td:last-child').textContent==='6','reorder quantity');
 whForm(tissue(),localStorage.getItem(keyStock),'Kiểm kê');
 popup.querySelector('input').value=5;popup.querySelectorAll('input')[1].value='Đếm lại';
 popup.querySelector('form').requestSubmit();
 assert(tissue().count===5&&tissue().moves.at(-1).delta===3,'count adjustment');
 document.querySelector('[data-mode=history]').click();
 assert($('stockBody').querySelectorAll('tbody tr').length===4,'includes confirmed medicine history');
 $('whAdd').click();
 [...popup.querySelectorAll('button')].find(b=>b.textContent==='Khăn ướt').click();
 popup.querySelector(".packEntry button").click();
 const wipes=popup.querySelectorAll('input');
 wipes[2].value=1;wipes[6].value=2;
 popup.querySelector('form').requestSubmit();
 const wet=stockItems(localStorage.getItem(keyStock)).find(r=>r.name==='Khăn ướt');
 assert(wet.count===11&&wet.packName==='lốc'&&wet.unit==='bịch','wet wipes preset');
 for(const action of ['Nhập','Đã dùng']){
   const raw49=localStorage.getItem(keyStock);
   whForm(stockItems(raw49).find(r=>r.name===wet.name),raw49,action);
   assert(!popup.querySelector('.packEntry'),'pack settings only on edit');
   const sel49=popup.querySelector('.quantityRow select');
   sel49.value='lốc';sel49.onchange();
   popup.querySelector('.quantityRow input').value=2;
   popup.querySelector('form').requestSubmit();
   const saved49=stockItems(localStorage.getItem(keyStock)).find(r=>r.name===wet.name);
   assert(saved49.count===(action==='Nhập'?21:11)&&saved49.boxSize===5,'two packs in/out');
 }
 whForm(wet,localStorage.getItem(keyStock),'Sửa');
 const kind=popup.querySelector('.packEntry select');
 kind.value='thùng';kind.onchange();
 popup.querySelector('.packEntry input').value=12;
 popup.querySelector('form').requestSubmit();
 const revised=stockItems(localStorage.getItem(keyStock)).find(r=>r.name==='Khăn ướt');
 assert(revised.packName==='thùng'&&revised.boxSize===12&&revised.count===11,'edit packaging without recount');
 localStorage.removeItem(keyStock);tab('report');
 assert($('stockPanel').hidden&&!$('rxBox').contains($('stockPanel')),'independent tab');
 assert(slots.length===2&&slots[0].done&&!slots[1].done,'independent confirmation');
 const pair=infusionReminder(slots,true,new Set());
 assert(pair.querySelectorAll('.ivPart').length===2&&!pair.querySelector(':scope > button'),'two rows');
 const second={...log,plan:rows[1].plan,revision:2,slot:'07:00',seq:4};
 rxRows.push(second);
 assert(rxSlots(rxToday()).every(x=>x.done),'both confirmed');
 rxRows.push({...second,seq:5,outcome:'undo'});
 assert(!rxSlots(rxToday())[1].done&&rxSlots(rxToday())[0].done,'undo second only');
}
""")
            assert not errors and not calls, (errors, calls)
        if host == "preview.vercel.app":
            page.goto(url)
            page.set_viewport_size({"width": 1366, "height": 768})
            page.evaluate("""()=>{
              cloudRole='admin';cloudUser={id:'demo'};rxLoaded=true;showRole();tab('stock');
              const items=Array.from({length:40},(_,i)=>({name:'Test '+i,unit:'hộp',min:1,count:1}));
              localStorage.setItem(stockKey(),JSON.stringify(items));renderStock(true);
              const body=$('stockBody'),top=el=>el.getBoundingClientRect().top;
              const positions=()=>['whStats','whSearch','whViews','whSide','whAdd'].map(id=>top($(id))).join();
              const before=positions(),row=body.querySelector('tbody tr'),y=top(row);
              body.scrollTop=400;
              if(before!==positions()||top(row)>=y||Math.abs(top(body.querySelector('th'))-top(body))>1)
                throw Error('Desktop stock header moved or rows did not scroll');
            }""")
            page.click('#whAdd')
            page.click('#whHeading')
            assert page.is_visible('#whDialog')
            page.mouse.click(3, 3)
            assert not page.is_visible('#whDialog')
            assert page.evaluate("stockItems(localStorage.getItem(stockKey())).length===40")
        page.close()
    browser.close()
print("OK: production aliases, preview isolation, login gate, volumes and import")
