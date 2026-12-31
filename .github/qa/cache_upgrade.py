from qa_common import root,reports,launch
from gateway_fixture import Fixture
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from datetime import date,timedelta
import hashlib,json,re
old_url='pricing-policy.js?v=SET-2027-CHAUFFEUR-R3'
html=(root/'index.html').read_text(encoding='utf-8')
js=(root/'pricing-policy.js').read_text(encoding='utf-8')
version=re.search(r'version:"([^"]+)"',js).group(1)
fingerprint=hashlib.sha256(js.encode('utf-8')).hexdigest()[:16]
expected_url=f'pricing-policy.js?v={version}-{fingerprint}'
current_url=re.search(r'src="(pricing-policy\.js\?[^"]+)"',html).group(1)
# Replay the prior R3 fare policy on its former URL.
old_js=js.replace(version,'SET-2027-CHAUFFEUR-R3').replace(
 'Object.freeze({max:1,label:"1",oneWay:150}),Object.freeze({max:4,label:"2-4",oneWay:175}),Object.freeze({max:6,label:"5-6",oneWay:200})',
 'Object.freeze({max:2,label:"1-2",oneWay:175}),Object.freeze({max:4,label:"3-4",oneWay:200}),Object.freeze({max:6,label:"5-6",oneWay:225})')
assert 'max:2,label:"1-2",oneWay:175' in old_js
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)))
Thread(target=srv.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(srv.server_port)
checks=[]
def ck(v,label):
 assert v,label
 checks.append(label)
with sync_playwright() as p:
 b=launch(p)
 for width,entry,count,want,old in [(390,'index.html',1,150,175),(1280,'booking.html',4,175,200),(390,'index.html',6,200,225),(390,'booking.html',7,None,None)]:
  page=b.new_page(viewport={'width':width,'height':900})
  f=Fixture(page,base)
  replay=[]
  def stale(r):
   replay.append(r.request.url)
   r.fulfill(content_type='application/javascript',body=old_js,headers={'Cache-Control':'max-age=600'})
  page.route(base+'/'+old_url,stale)
  def fill():
   for k,v in {'#booking-date':(date.today()+timedelta(days=35)).isoformat(),'#full-name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid','#booking-time':'12:05'}.items():page.locator(k).fill(v)
   for k,v in {'#service-type':'transfer','#pickup':'cyril-e-king-airport','#dropoff':'red-hook','#number-of-passengers':str(count)}.items():page.locator(k).select_option(v)
   page.locator('#flight-number').fill('UA1234');page.locator('#luggage-pieces').fill('2')
   if count==7:page.locator('#overflow-count').fill('8')
  if old:
   # Negative control: same old asset URL, current independent gateway oracle.
   old_html=html.replace(current_url,old_url)
   def baseline(r):r.fulfill(content_type='text/html',body=old_html)
   page.route(base+'/index.html',baseline)
   page.goto(base+'/index.html');fill()
   ck(page.locator('#total-price').inner_text()==str(old),f'old cached fare {count} pax USD {old}')
   page.get_by_role('button',name='Review Reservation Request',exact=True).click()
   page.locator('#homepage-status').filter(has_text='Rate verification failed').wait_for()
   ck(page.locator('#reservation-review').is_hidden() and not f.requests and bool(replay),f'old cache blocks {count} pax review')
   page.unroute(base+'/index.html',baseline)
  # Explicit cached-response replay because Chromium routing disables network cache.
  replay.clear()
  page.goto(base+'/'+entry)
  if entry=='booking.html':page.wait_for_url('**/index.html#book')
  fill()
  ck(not replay and page.evaluate('window.SET_PUBLIC_PRICING.version')==version,f'fresh fingerprint bypasses prior response {count}')
  page.get_by_role('button',name='Review Reservation Request',exact=True).click()
  page.locator('#reservation-review').wait_for(state='visible')
  t=page.locator('#reservation-review-list').inner_text()
  if want:ck(('$'+str(want)+'.00') in t and '12:05 PM' in t,f'updated fare review {count} pax USD {want}')
  else:ck('8' in t and all(v not in t for v in ['$150.00','$175.00','$200.00']), 'overflow remains review only')
  ck(not f.requests and not f.commits, f'no send {count}')
  page.close()
 b.close()
srv.shutdown()
ck(current_url==expected_url,'content fingerprint exactly matches pricing bytes')
(reports/'cache-upgrade.json').write_text(json.dumps({'passed':len(checks),'checks':checks,'asset':current_url},indent=2),encoding='utf-8')
print('PASS',len(checks),'cache-upgrade and review checks; no reservation sent')
