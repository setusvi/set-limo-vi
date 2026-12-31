from pathlib import Path
from qa_common import root, reports, launch
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json,hashlib
stage=root
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(stage)));Thread(target=srv.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(srv.server_port)
checks=[]
def ck(v,label):
 if not v: raise AssertionError(label)
 checks.append(label)
def choose(page,sel,v):page.locator(sel).select_option(v,force=True)
def check_box(page,sel,state):
 box=page.locator(sel)
 box.scroll_into_view_if_needed()
 page.wait_for_timeout(200)
 box.set_checked(state,timeout=5000)
 assert box.is_checked()==state,sel
def hp(page,total,desc):
 ck(page.locator('#total-price').inner_text()==str(total),desc)
 ck(page.locator('#estimate-total-row').is_visible(),desc+' visible')
def hreview(page,desc):
 ck(not page.locator('#estimate-total-row').is_visible(),desc+' no numeric')
 ck(page.locator('#total-price').inner_text()=='',desc+' stale cleared')
def bp(page,total,desc):
 ck('$'+str(total) in page.locator('#pricingText').inner_text(),desc)
def breview(page,desc):
 x=page.locator('#pricingText').inner_text()
 ck('$' not in x and ('Quote' in x or 'quote' in x or 'Select' in x or 'vehicle' in x),desc+': '+x)
with sync_playwright() as p:
 b=launch(p)
 for width in [320,390,800,1280]:
  page=b.new_page(viewport={'width':width,'height':850})
  page.context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and r.request.method=='GET' else r.abort())
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'/index.html')
  ck(page.locator('.hero-brand').inner_text().strip().upper()=='SUPERB',f'{width} original wordmark')
  ck(page.locator('.hero-descriptor').inner_text().strip().upper()=='EXECUTIVE TRANSPORTATION',f'{width} original subtitle')
  ck(page.locator('.hero-divider > span').count()==2 and page.locator('.hero-divider > i').count()==1,f'{width} original diamond with two lines')
  brand,descriptor,divider=page.evaluate("() => ['.hero-brand','.hero-descriptor','.hero-divider'].map(s=>{const r=document.querySelector(s).getBoundingClientRect();return {y:r.top,height:r.height}})")
  ck(brand['y']+brand['height']<=descriptor['y'] and descriptor['y']+descriptor['height']<=divider['y'],f'{width} stacked geometry')
  ck(page.locator('.hero-title').evaluate('(e)=>e.scrollWidth<=e.clientWidth'),f'{width} no heading overflow')
  ck(page.locator('.hero-divider i').evaluate('(e)=>getComputedStyle(e).transform')!='none',f'{width} diamond rotation')
  page.locator('#home').screenshot(path=str(reports/f'header-{width}.png'))
  expected=[['transfer','Airport & Private Transfers','Point-to-Point Transfer'],['private-charter','Private Chauffeur (Hourly / Daily)','Private Charter / Chauffeur'],['event','Weddings & Special Events','Event Service'],['multi-day','Multi-Day / On-Call Service','Multi-Day / On-Call Transportation']]
  actual=page.locator('#service-type option').evaluate_all('(options) => options.filter(o=>o.value).map(o=>[o.value,o.textContent,o.dataset.bookingLabel])')
  ck(actual==expected,f'{width} customer labels and preserved booking identifiers')
  nav=page.locator('nav a[href="#book"]');ck(nav.count()==1 and nav.inner_text()=='Reserve Now',f'{width} reserve navigation label');ck(page.locator('#book').count()==1,f'{width} reservation target exists')
  ck(page.locator('#book h2').inner_text()=='Reservation Request' and page.locator('#submit-button').inner_text()=='Review Reservation Request',f'{width} clear request action')
  ck(not page.locator('#service-price-guidance').is_visible(),f'{width} blank choice hides guidance')
  home_locations=page.locator('#pickup option').evaluate_all('(els)=>els.filter(e=>e.value).map(e=>e.textContent)');ck(len(home_locations)==26 and home_locations==page.locator('#dropoff option').evaluate_all('(els)=>els.filter(e=>e.value).map(e=>e.textContent)'),f'{width} unified home route list')
  choose(page,'#service-type','transfer')
  ck(page.locator('#passenger-capacity-help').count()==0,f'{width} no loose passenger text')
  ck(page.locator('#number-of-passengers').input_value()=='' and page.locator('#number-of-passengers option').first.inner_text()=='' and page.locator('#number-of-passengers option').first.get_attribute('hidden') is not None,f'{width} empty passenger selector')
  ck(not page.locator('#number-of-passengers').evaluate('(e)=>e.validity.valid'),f'{width} selection remains required')
  ck(page.locator('#number-of-passengers option').evaluate_all('(o)=>o.map(e=>e.value)')==['','1','2','3','4','5','6','7'],f'{width} passenger numeric choices unchanged')
  ck(page.locator('#number-of-passengers option[value="7"]').inner_text()=='7+ (additional vehicle required)',f'{width} overflow dropdown label')
  ck('Superb Executive Transportation offers private chauffeur service in St. Thomas, with St. John service by arrangement.' in page.locator('body').inner_text() and 'Our executive van seats up to six passengers.' in page.locator('body').inner_text(),f'{width} approved About and capacity copy')
  ck(page.locator('#services .card h3').all_inner_texts()==['Airport & Private Transfers','Private Chauffeur (Hourly / Daily)','Weddings & Special Events','Multi-Day / On-Call Service'],f'{width} matching service cards')
  cards=page.locator('#services .card p').all_inner_texts();ck(len(cards)==4 and 'St. John by arrangement' in cards[0] and 'Hourly: 3–4 hours. Daily: 5–8 hours.' in cards[1] and 'corporate events' in cards[2] and 'daily itinerary' in cards[3],f'{width} concise service descriptions match actual offering')
  ck(not page.locator('#hours-requested-row').is_visible() and page.locator('#hours-requested').input_value()=='2',f'{width} transfer duration hidden with internal value')
  ck(not page.locator('#service-agreement-note').is_visible(),f'{width} transfer no extra agreement')
  guide=page.locator('#service-price-guidance')
  ck(guide.is_visible() and all(price in guide.inner_text() for price in ['$175 / $325','$200 / $375','$225 / $425']),f'{width} immediate complete airport tier guidance')
  for pax,ow,rt in [(1,175,325),(2,175,325),(3,200,375),(4,200,375),(5,225,425),(6,225,425)]:
   choose(page,'#number-of-passengers',str(pax));ck(f'{chr(36)}{ow} one-way / {chr(36)}{rt} round trip per vehicle' in guide.inner_text(),f'{width} immediate selected tier {pax}')
  hreview(page,f'{width} incomplete')
  choose(page,'#pickup','cyril-e-king-airport');choose(page,'#dropoff','red-hook')
  for i in range(1,7):
   one_way=[175,175,200,200,225,225][i-1];choose(page,'#number-of-passengers',str(i));hp(page,one_way,f'{width} airport {i}');ck(f'Estimated trip fare: {chr(36)}{one_way}' in guide.inner_text(),f'{width} inline estimate {i}')
  ck(not page.locator('#round-trip-discount-row').is_visible(),f'{width} discount hidden one-way')
  check_box(page,'#round-trip',True)
  for i in range(1,7):
   rt=[325,325,375,375,425,425][i-1];choose(page,'#number-of-passengers',str(i));hp(page,rt,f'{width} airport round trip {i}');ck(f'Estimated trip fare: {chr(36)}{rt}' in guide.inner_text(),f'{width} inline roundtrip {i}')
   ck(page.locator('#round-trip-discount-row').is_visible() and '-$25' in page.locator('#round-trip-discount-row').inner_text(),f'{width} visible $25 discount {i}')
  choose(page,'#number-of-passengers','7');hreview(page,f'{width} group 7');ck(page.locator('#passenger-warning').is_visible(),f'{width} overflow warning displayed after seven');ck('Additional vehicle' in guide.inner_text() and '$' not in guide.inner_text(),f'{width} inline seven quote');ck(page.locator('#submit-button').is_disabled() and page.locator('#overflow-count').is_visible(),f'{width} group requires exact count');page.locator('#overflow-count').fill('8');ck(page.locator('#submit-button').is_enabled() and page.locator('#total-price').inner_text()=='' and 'Call SET' not in page.locator('#passenger-warning').inner_text(),f'{width} group eight online quote only')
  choose(page,'#number-of-passengers','6');check_box(page,'#round-trip',False);hp(page,225,f'{width} return to six');ck(not page.locator('#round-trip-discount-row').is_visible(),f'{width} discount clears on one-way')
  choose(page,'#dropoff','st-john');hreview(page,f'{width} St John')
  choose(page,'#dropoff','villa-private-residence');hreview(page,f'{width} custom')
  choose(page,'#dropoff','red-hook');check_box(page,'#extra-stop',True);hreview(page,f'{width} extra stop')
  check_box(page,'#extra-stop',False)
  for service in ['private-charter','event','multi-day']:
   choose(page,'#service-type',service);hreview(page,f'{width} {service}');ck(page.locator('#hours-requested-row').is_visible()==(service!='multi-day'),f'{width} correct duration visibility {service}');ck(('$375' in guide.inner_text() if service=='private-charter' else 'Request for Quote' in guide.inner_text() and '$' not in guide.inner_text()),f'{width} inline quote {service}')
   ck('quote' in page.locator('#review-estimate-message').inner_text().lower(),f'{width} {service} quote text')
   notice=page.locator('#service-agreement-note')
   ck(notice.is_visible() and 'confirmed in writing' in notice.inner_text() and 'accept the quote' in notice.inner_text() and 'payment arrangements' in notice.inner_text() and 'service agreement' not in notice.inner_text(),f'{width} {service} confirmed booking wording')

  choose(page,'#service-type','private-charter')
  ck(page.locator('#hours-requested').input_value()=='3',f'{width} chauffeur starts at 3')
  ck(page.locator('#hours-requested option').all_text_contents()==['']+[f'{i} hours - '+('Hourly' if i<=4 else 'Daily') for i in range(3,9)]+['9+ hours - Custom quote'],f'{width} chauffeur packages')
  for hours,rate in [(3,375),(4,500),(5,550),(6,650),(7,725),(8,800)]:
   for pax in ('1','6'):
    choose(page,'#number-of-passengers',pax);choose(page,'#hours-requested',str(hours));ck(f'{chr(36)}{rate} per private vehicle' in guide.inner_text(),f'{width} package {hours} pax {pax}');hreview(page,f'{width} package {hours} pending confirmation')
  choose(page,'#hours-requested','9+');ck('Request for Quote' in guide.inner_text() and '$' not in guide.inner_text(),f'{width} extended quote');ck(page.locator('#special-requests').get_attribute('required') is not None and not page.locator('#special-requests').evaluate('(e)=>e.validity.valid'),f'{width} extended details required');page.locator('#special-requests').fill('10 hours; three stops');ck(page.locator('#special-requests').evaluate('(e)=>e.validity.valid'),f'{width} extended details accepted');page.locator('#special-requests').fill('')
  choose(page,'#hours-requested','8');choose(page,'#number-of-passengers','7');ck('Additional vehicle' in guide.inner_text() and '$' not in guide.inner_text(),f'{width} chauffeur overflow quote');choose(page,'#number-of-passengers','6')
  choose(page,'#dropoff','st-john');ck('Request for Quote' in guide.inner_text() and '$' not in guide.inner_text(),f'{width} chauffeur St John quote');choose(page,'#dropoff','red-hook')
  choose(page,'#hours-requested','8')
  choose(page,'#dropoff','ritz-carlton-st-thomas')
  ck(page.locator('#hours-requested').input_value()=='8',f'{width} route change preserves chauffeur choice')
  choose(page,'#service-type','event')
  ck(page.locator('#hours-requested').input_value()=='3',f'{width} event reset to 3')
  ck(page.locator('#hours-requested option').all_text_contents()==['']+[f'{i} hours' for i in range(3,13)],f'{width} event 3-12')
  choose(page,'#hours-requested','11')
  choose(page,'#number-of-passengers','4')
  ck(page.locator('#hours-requested').input_value()=='11',f'{width} passenger change preserves event choice')
  choose(page,'#service-type','private-charter')
  ck(page.locator('#hours-requested').input_value()=='3',f'{width} chauffeur resets after event')
  choose(page,'#service-type','multi-day')
  ck(not page.locator('#hours-requested-row').is_visible() and page.locator('#hours-requested').input_value()=='',f'{width} multi-day clears single duration')
  choose(page,'#service-type','transfer')
  ck(not page.locator('#hours-requested-row').is_visible() and page.locator('#hours-requested').input_value()=='2',f'{width} transfer hidden planning allowance')
  choose(page,'#service-type','transfer');choose(page,'#pickup','red-hook');choose(page,'#dropoff','ritz-carlton-st-thomas');choose(page,'#number-of-passengers','4');hp(page,180,f'{width} known nonairport four preserved');ck('Estimated trip fare: $180' in guide.inner_text(),f'{width} inline nonairport estimate')
  check_box(page,'#round-trip',True);hp(page,360,f'{width} nonairport roundtrip unchanged');ck(not page.locator('#round-trip-discount-row').is_visible(),f'{width} no discount nonairport')
  check_box(page,'#round-trip',False)
  choose(page,'#number-of-passengers','5');hreview(page,f'{width} nonairport five unresolved')
  ck(not errors,'homepage runtime '+str(errors))
  page.goto(base+'/booking.html')
  errors.clear()
  for loc in ['#pickup','#dropoff','#returnPickup','#returnDropoff']:
   ck(home_locations==page.locator(loc+' option').evaluate_all('(els)=>els.filter(e=>e.value).map(e=>e.textContent)'),f'{width} identical destination list {loc}')
  ck('Airport & Private Transfers' in page.locator('#introPanel').inner_text() and page.locator('#introPanel a').get_attribute('href')=='index.html#book',f'{width} alternate clearly transfer-only with other services link')
  ck(page.locator('#reviewBtn').inner_text()=='Review Reservation Request' and page.locator('#submitBtn').text_content()=='Send Reservation Request',f'{width} alternate request buttons consistent')
  ck(page.locator('#passenger-capacity-help').count()==0,f'{width} alternate no loose passenger text')
  ck(page.locator('#passengers').input_value()=='' and page.locator('#passengers option').first.inner_text()=='' and page.locator('#passengers option').first.get_attribute('hidden') is not None,f'{width} alternate empty passenger selector')
  ck(not page.locator('#passengers').evaluate('(e)=>e.validity.valid'),f'{width} alternate selection remains required')
  ck(page.locator('#passengers option').evaluate_all('(o)=>o.map(e=>e.value)')==['','1','2','3','4','5','6','7'],f'{width} alternate numeric choices')
  ck(page.locator('#passengers option[value="7"]').inner_text()=='7+ (additional vehicle required)',f'{width} alternate overflow label')
  choose(page,'#pickup','Cyril E. King Airport');choose(page,'#dropoff','Red Hook Ferry Terminal');choose(page,'#roundtrip','no')
  for i in range(1,7):
   choose(page,'#passengers',str(i));bp(page,[175,175,200,200,225,225][i-1],f'{width} alternate airport {i}')
  choose(page,'#roundtrip','yes');choose(page,'#returnPickup','Red Hook Ferry Terminal');choose(page,'#returnDropoff','Cyril E. King Airport')
  for i in range(1,7):
   choose(page,'#passengers',str(i));bp(page,[325,325,375,375,425,425][i-1],f'{width} alternate round trip {i}');ck('$25 round-trip savings' in page.locator('#pricingText').inner_text(),f'{width} alternate savings {i}')
  choose(page,'#returnDropoff','The Ritz-Carlton, St. Thomas');breview(page,f'{width} alternate mixed route quote only')
  choose(page,'#returnDropoff','Cyril E. King Airport')
  choose(page,'#passengers','7');breview(page,f'{width} alternate group');ck(page.locator('#passenger-warning').is_visible() and page.locator('#overflow-count').is_visible(),f'{width} alternate overflow warning');page.locator('#overflow-count').fill('8');ck('Additional vehicle' in page.locator('#pricingText').inner_text() and '$' not in page.locator('#pricingText').inner_text() and 'Call SET' not in page.locator('#passenger-warning').inner_text(),f'{width} alternate exact online quote')
  choose(page,'#passengers','6');choose(page,'#roundtrip','no');bp(page,225,f'{width} alternate back to six')
  choose(page,'#dropoff','St. John-Connected Trip');breview(page,f'{width} alternate St John')
  choose(page,'#dropoff','Other / Custom Location');breview(page,f'{width} alternate custom')
  choose(page,'#pickup','Red Hook Ferry Terminal');choose(page,'#dropoff','The Ritz-Carlton, St. Thomas');choose(page,'#passengers','4');bp(page,180,f'{width} alternate known nonairport')
  choose(page,'#passengers','5');breview(page,f'{width} alternate unconfirmed nonairport')
  ck(not errors,'alternate runtime '+str(errors))
  page.goto(base+'/terms.html')
  ck('$600' not in page.locator('body').inner_text() and '$120' not in page.locator('body').inner_text(),f'{width} stale charter prices absent')
  ck('agreed in the individual quote before the reservation is confirmed' in page.locator('body').inner_text(),f'{width} current quote policy visible')
  ck('offers four service types' in page.locator('body').inner_text() and all(x in page.locator('body').inner_text() for x in ['Airport & Private Transfers','Private Chauffeur (Hourly / Daily)','Weddings & Special Events','Multi-Day / On-Call Service']),f'{width} terms four services match')
  ck(all(x=='Reserve Now' for x in page.locator('a[href="index.html#book"]').all_inner_texts()),f'{width} terms navigation consistent')
  ck('at least 24 hours' in page.locator('body').inner_text() and 'at least 48 hours' in page.locator('body').inner_text(),f'{width} cancellation periods preserved');ck('Weddings & Special Events, Multi-Day / On-Call Service, and St. John-related service require at least 48 hours' in page.locator('body').inner_text(),f'{width} event cancellation explicitly covered')
  page.goto(base+'/privacy.html');ck(all(x=='Reserve Now' for x in page.locator('a[href="index.html#book"]').all_inner_texts()) and page.locator('a[href="index.html#book"]').count()==2,f'{width} privacy nav consistent');ck('does not automatically confirm a reservation' in page.locator('body').inner_text(),f'{width} privacy request boundary unchanged');ck(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{width} privacy no horizontal overflow');ck(page.locator('h2').count()==13,f'{width} all privacy sections retained')
  page.close()
 b.close()
srv.shutdown()
(reports/'regression.json').write_text(json.dumps({'checks':checks,'passed':len(checks),'sha256':{f:hashlib.sha256((stage/f).read_bytes()).hexdigest() for f in ['index.html','booking.html','pricing-policy.js','terms.html','privacy.html']}},indent=2))
print('PASS',len(checks),'isolated actual browser checks; no submissions or external requests')
