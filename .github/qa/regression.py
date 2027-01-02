from qa_common import root, reports, launch
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
import json

class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
checks=[]
def ck(v,label):
 assert v,label
 checks.append(label)

with sync_playwright() as p:
 b=launch(p)
 for width in [320,390,800,1280]:
  for entry in ['index.html','booking.html']:
   page=b.new_page(viewport={'width':width,'height':850});t=f'{width} {entry}';errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and r.request.method=='GET' else r.abort())
   page.goto(base+'/'+entry)
   if entry=='booking.html':page.wait_for_url('**/index.html#book')
   g=lambda x:page.locator('#'+x);s=g('service-type');h=g('hours-requested');fare=g('price-breakdown');pax=g('number-of-passengers');pick=g('pickup');drop=g('dropoff');rt=g('round-trip');stop=g('extra-stop');note=g('special-requests')
   hint=lambda:h.locator('option:checked').inner_text()
   def numeric(total,desc):ck(g('total-price').inner_text()==str(total) and g('estimate-total-row').is_visible(),t+' '+desc)
   def manual(desc):ck(not g('estimate-total-row').is_visible() and g('total-price').inner_text()=='',t+' '+desc+' no stale numeric')
   def choose(e,v):e.select_option(str(v),force=True)
   def toggle(e,state):e.scroll_into_view_if_needed();e.set_checked(state,timeout=5000);ck(e.is_checked()==state,t+' route option')
   ck(g('booking-form').count()==1 and g('book').count()==1,t+' canonical form')
   ck(page.locator('.hero-brand').inner_text().strip().upper()=='SUPERB' and page.locator('.hero-descriptor').inner_text().strip().upper()=='EXECUTIVE TRANSPORTATION',t+' original wordmark')
   ck(page.locator('.hero-divider > span').count()==2 and page.locator('.hero-divider > i').count()==1 and page.locator('.hero-divider i').evaluate('(e)=>getComputedStyle(e).transform')!='none',t+' diamond motif')
   ck(page.locator('.hero-title').evaluate('(e)=>e.scrollWidth<=e.clientWidth') and page.evaluate('document.documentElement.scrollWidth<=innerWidth'),t+' no horizontal overflow')
   brand,descriptor,divider=page.evaluate("() => ['.hero-brand','.hero-descriptor','.hero-divider'].map(s=>{const r=document.querySelector(s).getBoundingClientRect();return {y:r.top,height:r.height}})")
   ck(brand['y']+brand['height']<=descriptor['y'] and descriptor['y']+descriptor['height']<=divider['y'],t+' stacked geometry')
   ck(page.locator('#home .brand-triad li span').all_inner_texts()==['Luxury','Comfort','Discreet'],t+' owner branding')
   expected=[['transfer','Airport & Private Transfers','Point-to-Point Transfer'],['event','Weddings, Funerals & Special Events','Event Service'],['private-charter','Private Chauffeur','Private Charter / Chauffeur']]
   ck(s.locator('option').evaluate_all('(xs)=>xs.filter(o=>o.value).map(o=>[o.value,o.textContent,o.dataset.bookingLabel])')==expected,t+' three exact choices and stable identifiers')
   ck(page.locator('#services .service-item h3').count()==3 and [' '.join(x.split()).lower() for x in page.locator('#services .service-item h3').all_inner_texts()]==['private transfers','special occasions','business & corporate'],t+' unified service hierarchy')
   ck('Our executive van seats up to six passengers.' in page.locator('body').inner_text(),t+' approved capacity copy')
   ck(page.locator('nav a[href="#book"]').count()==1 and page.locator('nav a[href="#book"]').inner_text()=='Reserve Now' and g('submit-button').inner_text()=='Review Reservation Request',t+' clear action')
   ck(pick.locator('option').evaluate_all('(xs)=>xs.filter(e=>e.value).map(e=>e.textContent)')==drop.locator('option').evaluate_all('(xs)=>xs.filter(e=>e.value).map(e=>e.textContent)') and pick.locator('option').count()==27,t+' unified route list')
   ck(rt.is_disabled() and rt.is_visible() and stop.is_visible(),t+' initial route choices');choose(s,'transfer')
   ck(rt.is_enabled() and h.is_visible() and h.is_disabled() and h.input_value()=='2' and 'From $150' in hint() and fare.is_hidden(),t+' fixed allowance and nonduplicate partial fare')
   ck(pax.input_value()=='' and not pax.evaluate('(e)=>e.validity.valid') and pax.locator('option').evaluate_all('(xs)=>xs.map(e=>e.value)')==['','1','2','3','4','5','6','7'],t+' required party options')
   ck(pax.locator('option[value="7"]').inner_text()=='7+ (additional vehicle required)',t+' clear capacity')
   for count,amount in [(1,150),(2,175),(3,175),(4,175),(5,200),(6,200)]:
    choose(pax,count);ck(f'From ${amount}' in hint() and fare.is_hidden(),t+f' partial one-way {count}')
   toggle(rt,True)
   for count,amount in [(1,275),(2,325),(3,325),(4,325),(5,375),(6,375)]:
    choose(pax,count);ck(f'From ${amount}' in hint() and fare.is_hidden(),t+f' partial round trip {count}')
   toggle(rt,False);ck(g('return-trip-section').is_hidden(),t+' one-way clears return')
   choose(pick,'cyril-e-king-airport');choose(drop,'red-hook')
   for count,ow,roundtrip in [(1,150,275),(2,175,325),(3,175,325),(4,175,325),(5,200,375),(6,200,375)]:
    choose(pax,count);numeric(ow,f'airport one-way {count}');ck(f'${ow}' in hint() and f'${ow} one way' in fare.inner_text(),t+' exact one-way presentation')
    toggle(rt,True);numeric(roundtrip,f'airport round-trip {count}');ck(f'${roundtrip}' in hint() and 'Save $25' in g('round-trip-discount-row').inner_text(),t+' approved discount');toggle(rt,False)
   choose(pax,7);manual('overflow');ck(g('submit-button').is_disabled() and g('overflow-count').is_visible(),t+' exact count required');g('overflow-count').fill('6');ck(g('passenger-warning').is_visible() and g('submit-button').is_disabled(),t+' invalid count');g('overflow-count').fill('8');ck(g('submit-button').is_enabled() and 'Custom Quote' in hint(),t+' additional vehicle online quote');choose(pax,6);numeric(200,'one vehicle restored')
   choose(drop,'st-john');manual('St John');ck(h.input_value()=='3' and 'Custom Quote' in hint(),t+' St John allowance')
   choose(drop,'villa-private-residence');g('dropoff-address').fill('Fictional Villa A');manual('custom');ck(not note.evaluate('(e)=>e.required') and 'Custom Quote' in hint(),t+' exact address without duplicated notes')
   choose(pick,'villa-private-residence');g('pickup-address').fill('Fictional Villa B');ck(not g('route-warning').is_visible() and 'Custom Quote' in hint() and fare.is_visible(),t+' distinct custom same category');g('pickup-address').fill('Fictional Villa A');ck(g('route-warning').is_visible() and fare.is_hidden(),t+' equal actual address blocked')
   choose(pick,'red-hook');choose(drop,'ritz-carlton-st-thomas');choose(pax,4);numeric(180,'known non-airport four');toggle(rt,True);numeric(360,'non-airport round trip');ck(g('round-trip-discount-row').is_hidden(),t+' no inappropriate discount');toggle(rt,False);choose(pax,5);manual('unresolved non-airport five');choose(pax,4);toggle(stop,True);manual('extra stop');ck(g('stop-details').evaluate('(e)=>e.required'),t+' stop details required');toggle(stop,False)
   for service,rates in [('private-charter',[375,500,550,650,725,800]),('event',[375,500,625,750,875,1000])]:
    choose(s,service);ck(h.input_value()=='3' and rt.is_hidden(),t+' correct duration reset and route controls')
    for hours,rate in enumerate(rates,3):
     for count in [1,6]:
      choose(pax,count);choose(h,hours);ck(f'${rate}' in hint() and f'${rate}' in fare.inner_text() and 'ESTIMATED FARE' in fare.inner_text(),t+f' {service} {hours}h {count} pax');manual(service+' owner review')
    choose(h,'9+');ck('Custom Quote' in hint() and note.evaluate('(e)=>e.required&&!e.validity.valid'),t+' extended itinerary required');note.fill('10 hours; three stops');ck(note.evaluate('(e)=>e.validity.valid'),t+' extended details accepted');note.fill('');choose(h,8);choose(pax,7);g('overflow-count').fill('8');ck('Custom Quote' in hint(),t+' overflow quote');choose(pax,6);choose(drop,'st-john');ck('Custom Quote' in hint(),t+' St John timed quote');choose(drop,'ritz-carlton-st-thomas');ck(h.input_value()=='8',t+' route retains duration')
   choose(s,'private-charter');choose(h,'multi-day');ck(g('multi-day-end-date').is_visible() and g('multi-day-end-date').evaluate('(e)=>e.required') and note.evaluate('(e)=>e.required') and 'Quote' in hint(),t+' grouped multi-day requires end and itinerary');ck(note.get_attribute('placeholder')=='Daily times and stops.',t+' concise itinerary prompt');choose(s,'transfer');ck(h.is_disabled() and h.input_value()=='2' and g('multi-day-end-date').is_hidden(),t+' transfer restores mode')
   ck(g('booking-time').get_attribute('type')=='time' and g('booking-time').get_attribute('step')=='60',t+' exact minutes');ck(page.evaluate("Boolean(document.querySelector('#full-name').compareDocumentPosition(document.querySelector('#price-breakdown')) & Node.DOCUMENT_POSITION_FOLLOWING)"),t+' final fare follows contact and details');ck('not a confirmed reservation' in g('reservation-review').text_content() and g('review-policy-links').locator('a[href="terms.html"]').count()==1,t+' review authorization and terms retained')
   ck(not errors,t+' no runtime errors');page.goto(base+'/terms.html');terms=page.locator('body').inner_text();ck('offers three service types' in terms and all(x in terms for x in ['Airport & Private Transfers','Private Chauffeur','Weddings, Funerals & Special Events','Multi-Day / On-Call service']),t+' terms match three categories');ck('$600' not in terms and '$120' not in terms and 'agreed in the individual quote before the reservation is confirmed' in terms,t+' no stale fixed terms rates');ck('at least 24 hours' in terms and 'qualify for a full refund' in terms and 'less than 24 hours' in terms and 'non-refundable' in terms and 'No-shows are non-refundable' in terms,t+' approved refund/no-show policy');ck('Flight cancellations or major travel disruptions are exceptions' in terms and 'new bookings across our service types' in terms and 'Existing reservations remain subject to the terms communicated' in terms,t+' disruption/prospective policy');ck('EmailJS' not in terms and 'PayPal for payment processing' in terms and all(x=='Reserve Now' for x in page.locator('a[href="index.html#book"]').all_inner_texts()),t+' provider and navigation disclosures')
   page.goto(base+'/privacy.html');ck('does not automatically confirm a reservation' in page.locator('body').inner_text() and page.locator('h2').count()==13 and page.evaluate('document.documentElement.scrollWidth<=innerWidth'),t+' privacy boundary and sections intact');ck(all(x=='Reserve Now' for x in page.locator('a[href="index.html#book"]').all_inner_texts()) and page.locator('a[href="index.html#book"]').count()==2,t+' privacy navigation');page.close()
 b.close()
srv.shutdown();(reports/'regression.json').write_text(json.dumps({'passed':len(checks),'checks':checks},indent=2),encoding='utf-8');print('PASS',len(checks),'website regression checks')
