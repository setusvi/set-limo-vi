"""Read-only asset/navigation checks for the existing checkout."""
from qa_common import root,reports,launch
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import hashlib,json
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)));Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
checks=[]
def ck(ok,label):
 assert ok,label
 checks.append(label)
# Exact approved flyer artwork includes the independently decoded canonical QR.
ck(hashlib.sha256((root/'png/flyer-preferred.png').read_bytes()).hexdigest()=='9d6cf6638b4c19e737ff9228839515235ab549737cebdb0fba41793ce51e8de4','Approved flyer artwork matches the exact decoded QR proof')
# Preserve the original assets for established routes and rollback.
ck(hashlib.sha256((root/'png/qr-booking.png').read_bytes()).hexdigest()=='f2377189de9029b972bee08aa9d033e2a7254c3d4a1587ac48624d6ee75c5190','QR matches verified canonical booking image; changes require re-decoding')
ck(hashlib.sha256((root/'png/van1.png').read_bytes()).hexdigest()=='bb7c36a48bfd1fe70593b3e86035052dcd34aabe24f657df2c2c8bd02d59df91','Original van photo is byte-for-byte unchanged')
ck(hashlib.sha256((root/'png/owner-guide-exterior.webp').read_bytes()).hexdigest()=='b376b0952ffe046a64ee926b46ef3966dfdd3f1f35bdbed51e33ab838cb59fd2','Approved gallery exterior matches exact reviewed candidate')
with sync_playwright() as p:
 b=launch(p)
 for width in [320,390,800,1280]:
  page=b.new_page(viewport={'width':width,'height':850},is_mobile=width<=390,has_touch=width<=390,reduced_motion='reduce')
  # Public stylesheet/font GET only; all gateway and non-GET requests remain blocked.
  page.context.route('**/*',lambda r:r.continue_() if r.request.method=='GET' and (r.request.url.startswith(base+'/') or r.request.url.startswith('https://fonts.googleapis.com/') or r.request.url.startswith('https://fonts.gstatic.com/')) else r.abort())
  for name in ['index.html','booking.html','terms.html','privacy.html','flyer.html']:
   resp=page.goto(base+'/'+name);ck(resp.status==200,f'{width} {name} reachable')
   if name=='booking.html':
    page.wait_for_url('**/index.html#book')
    page.wait_for_load_state()
    ck(page.locator('form#booking-form').count()==1,f'{width} QR routes to canonical form')
   ck(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{width} {name} fits screen')
   ck(page.locator('a[href="tel:+13406428686"]').count()==1 and page.locator('a[href="mailto:setlimovi@gmail.com"]').count()==1,f'{width} {name} international phone and email links')
   if name=='index.html':
    for section in ('services','gallery','book','home'):
     page.locator('nav a[href="#'+section+'"]').click()
     page.wait_for_function("id=>location.hash==='#'+id",arg=section)
     ck(page.locator('#'+section).is_visible(),f'{width} nav {section} works')
    ck(page.locator('label[for="booking-time"]').text_content().strip()=="Service Time",f'{width} clean pickup time label')
    t=page.locator('#booking-time')
    ck(t.get_attribute('type')=='time' and t.get_attribute('step')=='60' and t.input_value()=='',f'{width} blank native exact-minute control')
    t.fill('12:05')
    ck(t.input_value()=='12:05',f'{width} exact pickup minute works')
    svc=page.locator('#service-type')
    ck(svc.locator('option').evaluate_all("a=>a.map(o=>o.value)")==['','transfer','event','private-charter'],f'{width} exact three service choices retained')
    ck(page.locator('#services .service-item h3').evaluate_all("a=>a.map(e=>e.textContent.replace(/\\s+/g,' ').trim())")==['Private Transfers','Special Occasions','Business & Corporate'],f'{width} exact three public service categories')
    if page.evaluate('CSS.supports("appearance","base-select")&&CSS.supports("selector(select::picker(select))")'):
     ck(svc.evaluate('(e)=>getComputedStyle(e).appearance==="base-select"'),f'{width} native service menu styled')
    svc.select_option('transfer')
    ck(page.locator('#round-trip').is_visible() and page.locator('#extra-stop').is_visible(),f'{width} transfer shows round trip and extra stop')
    page.locator('#round-trip').check()
    rt=page.locator('#return-time')
    ck(rt.is_visible() and page.locator('label[for="return-time"]').text_content().strip()=="Return Time",f'{width} clean return time label')
    rt.fill('13:07')
    ck(rt.input_value()=='13:07',f'{width} exact return minute works')
    page.locator('#extra-stop').check()
    ck(page.locator('#stop-details').is_visible(),f'{width} extra stop details work')
    page.locator('#extra-stop').uncheck()
    page.locator('#round-trip').uncheck()
    single_width=page.locator('.service-type-row').bounding_box()['width']
    svc.select_option('private-charter')
    ck(not page.locator('#round-trip').is_visible() and page.locator('#hours-requested').is_visible(),f'{width} chauffeur retains duration and hides return')
    ck(page.locator('.service-type-row').evaluate('(e)=>e.classList.contains("with-hours")'),f'{width} paired service fields use full row')
    ck(page.locator('.service-type-row').bounding_box()['width']>=single_width,f'{width} paired service has enough width')
    for service in ('private-charter','event','transfer'):
     svc.select_option(service)
     ck(page.locator('#service-agreement-note').count()==0 and not page.get_by_text('We will confirm availability and send your quote.',exact=False).count(),f'{width} {service} redundant availability notice absent')
    ck(page.locator('#round-trip').is_visible() and page.locator('#extra-stop').is_visible(),f'{width} transfer controls restored after service switches')
    ck(page.locator('.service-type-row').evaluate('(e)=>e.classList.contains("with-hours")') and page.locator('#hours-requested').is_visible() and page.locator('#hours-requested').is_disabled(),f'{width} transfer included duration displayed read-only')
    svc.select_option('private-charter')
    hours=page.locator('#hours-requested');hours.select_option('9+')
    ck(page.locator('#special-requests').get_attribute('required') is not None and not page.locator('#multi-day-end-date').is_visible(),f'{width} extended chauffeur requires details, no multi-day date')
    hours.select_option('multi-day')
    ck(page.locator('#multi-day-end-date').is_visible() and page.locator('#multi-day-end-date').get_attribute('required') is not None and page.locator('label[for="booking-time"]').text_content()=='Start Time',f'{width} grouped chauffeur multi-day has date range')
    svc.select_option('transfer')
    ck(not page.locator('#multi-day-end-date').is_visible() and page.locator('label[for="booking-time"]').text_content()=='Service Time' and page.locator('#special-requests').get_attribute('required') is None,f'{width} transfer restores date/time and removes extended requirement')
    page.evaluate('document.fonts.ready')
    ck(page.evaluate('Array.from(document.fonts).some(f=>f.family.replaceAll(String.fromCharCode(34),String())==="Poppins"&&f.status==="loaded")&&document.fonts.check("16px Poppins")'),f'{width} actual Poppins font-face loaded before fit check')
    for field,key,alias,full in [('pickup','red-hook','Red Hook Ferry','Red Hook / Urman Victor Fredericks Marine Terminal'),('dropoff','downtown-charlotte-amalie','Charlotte Amalie','Downtown Charlotte Amalie / Edward W. Blyden IV Marine Terminal')]:
     route=page.locator('#'+field);route.select_option(key);display=page.locator('#'+field+'-display-alias')
     ck(display.is_visible() and display.inner_text()==alias and display.get_attribute('aria-hidden')=='true',f'{width} {field} closed label accessible native alias')
     ck(route.input_value()==key and route.locator('option:checked').inner_text()==full,f'{width} {field} canonical native value and full option retained')
     ck(display.evaluate('e=>e.scrollWidth<=e.clientWidth'),f'{width} {field} short label fits')
     cdp=page.context.new_cdp_session(page);cdp.send('DOM.enable');cdp.send('CSS.enable');doc=cdp.send('DOM.getDocument');node=cdp.send('DOM.querySelector',{'nodeId':doc['root']['nodeId'],'selector':'#'+field+'-display-alias'});fonts=cdp.send('CSS.getPlatformFontsForNode',{'nodeId':node['nodeId']})['fonts']
     ck(any(f.get('isCustomFont') and f.get('glyphCount',0)>0 and 'Poppins' in f.get('familyName','') for f in fonts),f'{width} {field} actual custom Poppins glyphs used');cdp.detach()
     display.scroll_into_view_if_needed();ck(display.evaluate('e=>{const r=e.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e.previousElementSibling}'),f'{width} {field} pointer reaches native picker')
    page.locator('#pickup').focus();page.locator('#pickup').press('End');ck(page.locator('#pickup').input_value()=='other' and page.locator('#pickup-display-alias').is_hidden(),f'{width} keyboard custom option updates display')
    page.locator('#gallery').scroll_into_view_if_needed()
    page.wait_for_function("Array.from(document.querySelectorAll('#gallery img')).every(i=>i.complete&&i.naturalWidth>0)")
    ck(page.locator('#gallery img').count()==3,f'{width} all gallery images loaded')
    exterior=page.locator('.gallery-owner-vehicle')
    ck(exterior.count()==1 and exterior.evaluate('(e)=>e.complete&&e.naturalWidth>0&&e.naturalHeight>0&&e.getAttribute("src")==="png/owner-guide-exterior.webp"&&getComputedStyle(e).objectPosition==="50% 75%"'),f'{width} exact approved gallery exterior loaded and positioned')
    ck(page.locator('.gallery-exterior-frame').count()==0,f'{width} obsolete plate overlay not rendered over owner image')
   if name=='flyer.html':
    artwork=page.locator('.flyer img[src="png/flyer-preferred.png?v=9d6cf6638b4c19e7"]')
    ck(artwork.count()==1 and artwork.evaluate('(e)=>e.complete&&e.naturalWidth===1122&&e.naturalHeight===1402'),f'{width} exact approved flyer artwork loaded')
    ck(page.locator('meta[name="robots"][content="noindex"]').count()==0,f'{width} public flyer remains indexable')
    # Map the exact public booking address to the existing local form; all other requests blocked.
    page.route('https://setusvi.github.io/set-limo-vi/',lambda r:r.fulfill(status=302,headers={'Location':base+'/index.html#book'},body=''))
    for selector in ('a.qr','a.callout'):
     page.goto(base+'/flyer.html')
     link=page.locator(selector+'[href="https://setusvi.github.io/set-limo-vi/#book"]')
     ck(link.count()==1 and link.is_visible() and link.get_attribute('aria-label') is not None,f'{width} {selector} accessible booking link')
     ck(link.evaluate('(e)=>!e.target||e.target==="_self"'),f'{width} {selector} stays in same tab')
     link.scroll_into_view_if_needed()
     ck(link.evaluate('(e)=>{const b=e.getBoundingClientRect();return document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===e}'),f'{width} {selector} actual hit target')
     link.click()
     page.wait_for_url('**/index.html#book')
     ck(len(page.context.pages)==1 and page.locator('form#booking-form').count()==1,f'{width} {selector} reaches booking form in original tab')
    page.goto(base+'/flyer.html')
    ck(page.locator('a.phone[href="tel:+13406428686"]').count()==1 and page.locator('a.email[href="mailto:setlimovi@gmail.com"]').count()==1,f'{width} contact fallbacks retained')
    for selector in ('a.phone','a.email'):
     page.locator(selector).scroll_into_view_if_needed()
     ck(page.locator(selector).evaluate('(e)=>{const b=e.getBoundingClientRect();return document.elementFromPoint(b.x+b.width/2,b.y+b.height/2)===e}'),f'{width} {selector} actual hit target')
    ck(page.locator('.homepage').count()==0 and page.locator('a[href="https://setusvi.github.io/set-limo-vi/"]').count()==0,f'{width} no redundant public URL line')
    ck(page.evaluate('Math.abs(document.querySelector("main").getBoundingClientRect().height-document.querySelector(".flyer").getBoundingClientRect().height)<1'),f'{width} no extra footer padding')
    ck(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{width} revised flyer fits screen')
   if name in ('privacy.html','terms.html'):
    ck(page.locator('nav a[href="index.html#book"]').inner_text()=='Reserve Now',f'{width} {name} booking nav correct')
    body=page.locator('main').inner_text()
    ck(('Groups of seven or more require an additional vehicle' in body and 'GitHub Pages for website hosting' in body and 'at least 24 hours' in body and 'Flight cancellations' in body) if name=='terms.html' else ('Luggage details' in body and 'confirmed transportation provider' in body and 'GitHub Pages for website hosting' in body and 'PayPal handles card entry' in body),f'{width} {name} policy matches actual service and providers')
    page.locator('nav a[href="index.html#book"]').click()
    page.wait_for_url('**/index.html#book')
    ck(page.locator('#booking-form').is_visible(),f'{width} {name} returns to actual booking form')
  page.close()
 b.close()
srv.shutdown()
(reports/'navigation.json').write_text(json.dumps({'checks':checks,'passed':len(checks)},indent=2),encoding='utf-8')
print('PASS',len(checks),'navigation, layout, gallery and QR checks')

