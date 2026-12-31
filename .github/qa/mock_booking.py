from pathlib import Path
from qa_common import root, reports, launch
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from datetime import date,timedelta
import json
q=root
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(q)));Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
cases=[];future=(date.today()+timedelta(days=35)).isoformat()
def ck(v,label):
 assert v,label
 cases.append(label)
def phone_checks(page,width,entry):
 label=f'{width} {entry}';ph=page.locator('#phone');ck(ph.input_value()=='' and not ph.get_attribute('placeholder'),label+' fresh field blank with no example');ph.fill('');ph.press_sequentially('3405550123')
 ck(ph.input_value()=='(340) 555-0123' and ph.evaluate('e=>e.checkValidity()'),label+' US phone formats while typing')
 ph.press('Backspace');ck(ph.input_value()=='(340) 555-012' and not ph.evaluate('e=>e.checkValidity()'),label+' incomplete validation')
 ph.fill('340555');ph.press('End');ph.press('Backspace');ck(ph.input_value()=='(340) 55',label+' removes preceding digit across dash')
 ph.fill('+13405550123');ck(ph.input_value()=='+1 (340) 555-0123' and ph.evaluate('e=>e.checkValidity()'),label+' pasted country code')
 ph.fill('+442079460958');ck(ph.input_value()=='+442079460958' and ph.evaluate('e=>e.checkValidity()'),label+' international number retained')
 ph.fill('340555012345');ck(not ph.evaluate('e=>e.checkValidity()'),label+' excessive digits rejected')
with sync_playwright() as w:
 b=launch(w)
 for width in (390,800,1280):
  page=b.new_page(viewport={'width':width,'height':900})
  page.add_init_script("window.__mockSends=[];window.emailjs={init:()=>{},send:async(a,b,p)=>{window.__mockSends.push({a,b,p});return {status:200}}}")
  page.context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and r.request.method=='GET' else r.abort())
  dialogs=[];page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
  page.goto(base+'/index.html')
  phone_checks(page,width,'home')
  for k,v in {'#booking-date':future,'#full-name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid'}.items():page.locator(k).fill(v)
  for k,v in {'#booking-time':'10:00','#service-type':'private-charter','#hours-requested':'6','#pickup':'red-hook','#dropoff':'red-hook','#number-of-passengers':'2'}.items():page.locator(k).select_option(v)
  page.locator('#submit-button').click()
  ck(page.locator('#reservation-review').is_visible() and page.evaluate('window.__mockSends.length')==0 and '$650' in page.locator('#reservation-review-list').inner_text(),f'{width} review shows fare and sends nothing')
  for dest,heading in [('terms.html','Terms and Conditions'),('privacy.html','Privacy Policy')]:
   with page.expect_popup() as popup:page.locator('#review-policy-links a[href="'+dest+'"]').click()
   doc=popup.value;doc.wait_for_load_state();ck(heading in doc.title(),f'{width} home review opens {dest}');doc.close()
  ck(page.locator('#reservation-review').is_visible() and page.locator('#hours-requested').input_value()=='6',f'{width} home details retained after policies')
  page.locator('#edit-reservation').click()
  page.locator('#hours-requested').select_option('7')
  page.locator('#submit-button').click()
  ck('$725' in page.locator('#reservation-review-list').inner_text() and page.evaluate('window.__mockSends.length')==0,f'{width} edit re-reviews new price')
  page.locator('#hours-requested').select_option('6')
  ck(not page.locator('#reservation-review').is_visible(),f'{width} updated input invalidates old review')
  page.locator('#submit-button').click()
  page.locator('#submit-button').click()
  page.wait_for_function('window.__mockSends.length===2',timeout=7000)
  page.wait_for_function("document.getElementById('submit-button').textContent==='Review Reservation Request'")
  sends=page.evaluate('window.__mockSends')
  ck(all(v['p']['phone']=='(202) 555-0101' for v in sends),f'{width} home exact formatted phone payload')
  ck(all(v['p']['manual_confirmation_required']=='Yes' and '$650 per private vehicle' in v['p']['pricing'] and v['p']['hours_requested']=='6 hours' for v in sends),f'{width} chauffeur mock payload preserves quote-only and rate')
  ck(any('confirm availability, pricing and reservation details' in d for d in dialogs),f'{width} request acknowledgment')
  page.reload()
  for k,v in {'#booking-date':future,'#full-name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid'}.items():page.locator(k).fill(v)
  for k,v in {'#booking-time':'10:00','#service-type':'transfer','#pickup':'red-hook','#dropoff':'ritz-carlton-st-thomas','#number-of-passengers':'7'}.items():page.locator(k).select_option(v)
  ck(page.locator('#overflow-count').is_visible() and page.locator('#submit-button').is_disabled(),f'{width} home group requires exact count')
  page.locator('#overflow-count').fill('8');ck(page.locator('#submit-button').is_enabled() and 'Call SET' not in page.locator('#passenger-warning').inner_text(),f'{width} home group quote allowed')
  page.locator('#submit-button').click();ck(page.locator('#reservation-review').is_visible() and '8' in page.locator('#reservation-review-list').inner_text(),f'{width} home eight group review')
  page.locator('#submit-button').click();page.wait_for_function('window.__mockSends.length===2',timeout=7000)
  ck(all(v['p']['passengers']=='8' and v['p']['manual_confirmation_required']=='Yes' and '$180' not in v['p']['pricing'] for v in page.evaluate('window.__mockSends')),f'{width} home exact eight quote payload')
  page.goto(base+'/booking.html')
  phone_checks(page,width,'flyer')
  for k,v in {'#name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid','#date':future}.items():page.locator(k).fill(v)
  for k,v in {'#time':'10:00 AM','#pickup':'Red Hook Ferry Terminal','#dropoff':'The Ritz-Carlton, St. Thomas','#passengers':'2','#roundtrip':'no'}.items():page.locator(k).select_option(v)
  page.locator('#reviewBtn').click()
  ck(page.locator('.review-title').inner_text()=='Review Your Reservation Request',f'{width} review')
  ck('$180' in page.locator('#reviewPricing').inner_text(),f'{width} alternate pricing')
  for dest,heading in [('terms.html','Terms and Conditions'),('privacy.html','Privacy Policy')]:
   with page.expect_popup() as popup:page.locator('#review-policy-links a[href="'+dest+'"]').click()
   doc=popup.value;doc.wait_for_load_state();ck(heading in doc.title(),f'{width} alternate review opens {dest}');doc.close()
  ck(page.locator('#reviewPanel').is_visible() and '$180' in page.locator('#reviewPricing').inner_text(),f'{width} alternate details preserved after policies')
  page.locator('#policyAgree').check()
  page.locator('#submitBtn').click()
  page.locator('#successPanel').wait_for(state='visible')
  ck(page.evaluate('window.__mockSends.length')==1,f'{width} alternate one mock send')
  ck(page.evaluate('window.__mockSends[0].p.phone')=='(202) 555-0101',f'{width} flyer exact formatted phone payload')
  ck(page.locator('#submitBtn').text_content()=='Send Reservation Request',f'{width} button restored')
  ck('confirm availability' in page.locator('.success-text').inner_text(),f'{width} success not confirmation')
  page.get_by_role('button',name='Book Another',exact=False).count() # confirm behavior by a fresh visit
  page.reload()
  for k,v in {'#name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid','#date':future}.items():page.locator(k).fill(v)
  for k,v in {'#time':'10:00 AM','#pickup':'Red Hook Ferry Terminal','#dropoff':'The Ritz-Carlton, St. Thomas','#passengers':'7','#roundtrip':'no'}.items():page.locator(k).select_option(v)
  ck(page.locator('#overflow-count').is_visible(),f'{width} flyer exact count field')
  page.locator('#overflow-count').fill('8');ck(page.locator('#reviewBtn').is_enabled() and 'Call SET' not in page.locator('#passenger-warning').inner_text(),f'{width} flyer online quote allowed')
  page.locator('#reviewBtn').click();ck(page.locator('#reviewPassengers').inner_text()=='8' and '$180' not in page.locator('#reviewPricing').inner_text(),f'{width} flyer exact group review')
  page.locator('#policyAgree').check();page.locator('#submitBtn').click();page.locator('#successPanel').wait_for(state='visible')
  v=page.evaluate('window.__mockSends[0].p');ck(v['passengers']=='8' and v['manual_confirmation_required']=='Yes' and '$180' not in v['pricing'],f'{width} flyer exact eight quote payload')
  page.close()
 b.close()
srv.shutdown()
(reports/'mock-journey.json').write_text(json.dumps({'passed':len(cases),'checks':cases},indent=2),encoding='utf-8')
print('PASS',len(cases),'mock journey UI and payload checks; no actual messages')

