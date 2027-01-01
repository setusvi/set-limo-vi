from qa_common import root,reports,launch
from gateway_fixture import Fixture
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from datetime import date,timedelta
import json
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)));Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
cases=[];future=(date.today()+timedelta(days=35)).isoformat()
def ck(v,label):assert v,label;cases.append(label)
with sync_playwright() as w:
 b=launch(w)
 for width in (390,800,1280):
  for entry in ('index.html','booking.html'):
   page=b.new_page(viewport={'width':width,'height':900})
   f=Fixture(page,base);label=f'{width} {entry}'
   def fill(service='private-charter',hours='6',airport=False):
    for k,v in {'#booking-date':future,'#full-name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid'}.items():page.locator(k).fill(v)
    page.locator('#booking-time').fill('12:05')
    for k,v in {'#service-type':service,'#pickup':'cyril-e-king-airport' if airport else 'red-hook','#dropoff':'ritz-carlton-st-thomas' if service=='transfer' else 'red-hook','#number-of-passengers':'2'}.items():page.locator(k).select_option(v)
    if service=='private-charter':page.locator('#hours-requested').select_option(hours)
    if airport:page.locator('#flight-number').fill('UA1234');page.locator('#luggage-pieces').fill('2')
   def review():
    page.get_by_role('button',name='Review Reservation Request',exact=True).click();page.locator('#reservation-review').wait_for(state='visible')
    return page.locator('#reservation-review-list').inner_text()
   def send():page.get_by_role('button',name='Send Reservation Request',exact=True).click()
   page.goto(base+'/'+entry)
   if entry=='booking.html':page.wait_for_url('**/index.html#book')
   ph=page.locator('#phone');ck(ph.input_value()=='' and not ph.get_attribute('placeholder'),label+' fresh field blank with no example');ph.fill('');ph.press_sequentially('3405550123')
   ck(ph.input_value()=='(340) 555-0123' and ph.evaluate('e=>e.checkValidity()'),label+' US phone formats while typing')
   ph.press('Backspace');ck(ph.input_value()=='(340) 555-012' and not ph.evaluate('e=>e.checkValidity()'),label+' deletion and incomplete validation')
   ph.fill('340555');ph.press('Backspace');ck(ph.input_value()=='(340) 55' and not ph.evaluate('e=>e.checkValidity()'),label+' backspace across dash')
   ph.fill('+13405550123');ck(ph.input_value()=='+1 (340) 555-0123' and ph.evaluate('e=>e.checkValidity()'),label+' pasted country code')
   ph.fill('+442079460958');ck(ph.input_value()=='+442079460958' and ph.evaluate('e=>e.checkValidity()'),label+' international number preserved')
   ph.fill('340555012345');ck(not ph.evaluate('e=>e.checkValidity()'),label+' excessive digits rejected not truncated')
   fill();review_text=review();ck('$650' in review_text and not f.requests,label+' quote review sends nothing');ck(f.estimates[-1]['legs'][0]['time']=='12:05' and '12:05 PM' in review_text,label+' exact 12:05 pickup shown and transmitted to estimate')
   for dest,heading in [('terms.html','Terms and Conditions'),('privacy.html','Privacy Policy')]:
    with page.expect_popup() as popup:page.locator('#review-policy-links a[href="'+dest+'"]').click()
    doc=popup.value;doc.wait_for_load_state();ck(heading in doc.title(),label+' opens '+dest);doc.close()
   ck(page.locator('#reservation-review').is_visible() and page.locator('#hours-requested').input_value()=='6',label+' retained after policies')
   page.locator('#edit-reservation').click();page.locator('#hours-requested').select_option('7');ck('$725' in review() and not f.requests,label+' edit re-review')
   page.locator('#hours-requested').select_option('6');ck(not page.locator('#reservation-review').is_visible(),label+' invalidates old review')
   review();page.evaluate('window._qaFailVerification=true');send()
   page.locator('#homepage-status').filter(has_text='Verification failed').wait_for()
   ck(not f.requests and '"state":"pending"' not in page.evaluate('JSON.stringify(localStorage)'),label+' verification failure no false pending')
   page.locator('#hours-requested').select_option('7');review();page.locator('#hours-requested').select_option('6');review()
   f.lost=True;send();page.locator('#homepage-status').filter(has_text='Failed to fetch').wait_for()
   ck(len(f.commits)==1,label+' lost response durable once')
   page.reload();fill();review();send();page.locator('#homepage-status').filter(has_text='Awaiting SET acceptance').wait_for()
   ck(len(f.requests)==2 and len(f.commits)==1 and f.requests[0]['requestId']==f.requests[1]['requestId'],label+' retry stable request id')
   payload=f.requests[0];ck(payload['phone']=='(202) 555-0101',label+' formatted phone reaches canonical request');ck(payload['homepage']['hours']==6 and payload['homepage']['service']=='private-charter' and 'Rate pending owner review' in page.locator('#homepage-status').inner_text(),label+' hours and quote-only correct')
   ck('case@example.invalid' not in page.evaluate('JSON.stringify(localStorage)'),label+' retry storage no email')
   ref=list(f.commits.values())[0][1];page.reload();page.locator('#homepage-status').filter(has_text=ref).wait_for()
   ck(page.locator('#submit-button').is_hidden() and len(f.requests)==2,label+' receipt persists no duplicate')
   page.get_by_role('button',name='Start another request',exact=True).click();page.get_by_role('button',name='Review Reservation Request',exact=True).wait_for()
   fill(service='transfer',airport=True);f.bad_rate=True;page.locator('#submit-button').click();page.locator('#homepage-status').filter(has_text='Rate verification failed').wait_for()
   ck(page.locator('#reservation-review').is_hidden() and len(f.commits)==1,label+' mismatch blocks review/send')
   ck('$175.00' in review() and len(f.requests)==2,label+' correct transfer review')
   send();page.locator('#homepage-status').filter(has_text='Awaiting SET acceptance').wait_for()
   ck(len(f.commits)==2 and 'Estimated $175.00' in page.locator('#homepage-status').inner_text() and 'No reservation is confirmed' in page.locator('#homepage-status').inner_text(),label+' distinct booking and no false confirmation')
   page.get_by_role('button',name='Start another request',exact=True).click();fill(service='transfer',airport=True);page.locator('#number-of-passengers').select_option('7')
   ck(page.locator('#overflow-count').is_visible() and page.locator('#submit-button').is_disabled(),label+' seven plus requires actual count')
   page.locator('#overflow-count').fill('6');ck(page.locator('#submit-button').is_disabled(),label+' invalid extra count blocked')
   page.locator('#overflow-count').fill('8');ck(page.locator('#submit-button').is_enabled() and 'Call SET' not in page.locator('#passenger-warning').inner_text(),label+' eight online request allowed')
   wording=review();ck('8' in wording and all(v not in wording for v in ['$150.00','$175.00','$200.00']),label+' eight review no single-vehicle price')
   send();page.locator('#homepage-status').filter(has_text='Awaiting SET acceptance').wait_for()
   ck(len(f.commits)==3 and f.requests[-1]['partySize']==8 and 'Rate pending owner review' in page.locator('#homepage-status').inner_text(),label+' exact eight durable quote payload')
   page.get_by_role('button',name='Start another request',exact=True).click();fill(service='multi-day')
   details=page.locator('#special-requests');before_estimates=len(f.estimates);before_requests=len(f.requests)
   ck(details.get_attribute('required') is not None and page.locator('label[for="special-requests"]').text_content()=='Itinerary (required)',label+' multi-day clearly requires itinerary')
   for empty in ('','   '):
    details.fill(empty);page.get_by_role('button',name='Review Reservation Request',exact=True).click()
    ck(not details.evaluate('e=>e.validity.valid') and 'daily start/end times' in details.evaluate('e=>e.validationMessage') and len(f.estimates)==before_estimates and len(f.requests)==before_requests and not page.locator('#reservation-review').is_visible(),label+' blank itinerary blocks review')
   itinerary='March 1 and 2, 9:00 AM to 4:00 PM daily; Red Hook and hotel stops'
   details.fill(itinerary);wording=review()
   ck('Itinerary' in wording and itinerary in wording and f.estimates[-1]['notes']==itinerary and f.estimates[-1]['homepage']['service']=='multi-day' and len(f.requests)==before_requests,label+' itinerary reaches quote review without submission')
   page.locator('#edit-reservation').click();details.fill('');page.locator('#number-of-passengers').select_option('7');page.locator('#overflow-count').fill('8')
   page.get_by_role('button',name='Review Reservation Request',exact=True).click()
   ck(not details.evaluate('e=>e.validity.valid') and not page.locator('#reservation-review').is_visible(),label+' multi-day overflow still requires itinerary')
   details.fill(itinerary);wording=review();ck(itinerary in wording and all(val not in wording for val in ('$150.00','$175.00','$200.00')),label+' overflow itinerary and custom quote preserved')
   page.locator('#edit-reservation').click();page.locator('#service-type').select_option('event');details.fill('')
   ck(details.get_attribute('required') is None and details.evaluate('e=>e.validity.valid') and page.locator('label[for="special-requests"]').text_content()=='Ride Details',label+' no stale itinerary requirement when switching service')
   page.locator('#service-type').select_option('multi-day');details.fill(itinerary);review();send();page.locator('#homepage-status').filter(has_text='Awaiting SET acceptance').wait_for()
   ck(len(f.commits)==4 and f.requests[-1]['notes']==itinerary and f.requests[-1]['partySize']==8 and f.requests[-1]['homepage']['service']=='multi-day',label+' multi-day itinerary durable in isolated quote request')
   page.close()
 b.close()
srv.shutdown()
(reports/'mock-journey.json').write_text(json.dumps({'passed':len(cases),'checks':cases},indent=2),encoding='utf-8')
print('PASS',len(cases),'synthetic gateway UI and payload checks; no actual messages or transactions')
