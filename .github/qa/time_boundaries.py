from qa_common import root,reports,launch
from gateway_fixture import Fixture
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from datetime import datetime,timezone
import json
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)));Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
checks=[]
def ck(v,label):assert v,label;checks.append(label)
with sync_playwright() as w:
 b=launch(w)
 for tz in ('America/St_Thomas','America/Los_Angeles','Asia/Tokyo'):
  for entry in ('index.html','booking.html'):
   page=b.new_page(viewport={'width':390,'height':900},timezone_id=tz)
   fixture=Fixture(page,base);page.clock.install(time=datetime(2027,1,2,2,0,tzinfo=timezone.utc))
   page.goto(base+'/'+entry)
   if entry=='booking.html':page.wait_for_url('**/index.html#book')
   label=tz+' '+entry
   ck(page.locator('#booking-date').get_attribute('min')=='2027-01-01',label+' VI date')
   dialogs=[];page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
   for k,v in {'#booking-date':'2027-01-01','#booking-time':'21:45','#full-name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid'}.items():page.locator(k).fill(v)
   for k,v in {'#service-type':'transfer','#pickup':'red-hook','#dropoff':'ritz-carlton-st-thomas','#number-of-passengers':'2'}.items():page.locator(k).select_option(v)
   page.locator('#submit-button').click()
   ck(any('future time' in x for x in dialogs) and page.locator('#reservation-review').is_hidden(),label+' past pickup rejected')
   page.locator('#booking-time').fill('22:07');page.locator('#submit-button').click()
   ck('Same-day requests are call-first' in page.locator('#homepage-status').inner_text() and not fixture.estimates,label+' same-day call-first')
   page.locator('#booking-date').fill('2027-01-02')
   round_trip=page.locator('#round-trip');round_trip.scroll_into_view_if_needed();page.wait_for_timeout(250);round_trip.check(timeout=5000);assert round_trip.is_checked(),label+' round trip selected'
   page.locator('#return-date').fill('2027-01-02');page.locator('#return-time').fill('22:00')
   page.locator('#submit-button').click()
   ck(any('Return trip must be after' in x for x in dialogs) and page.locator('#reservation-review').is_hidden(),label+' earlier return rejected')
   dialogs.clear();page.locator('#return-time').fill('22:07');page.locator('#submit-button').click()
   ck(any('Return trip must be after' in x for x in dialogs) and not fixture.estimates,label+' equal return rejected')
   page.locator('#return-time').fill('22:08');page.locator('#submit-button').click()
   page.locator('#reservation-review').wait_for(state='visible');ck('$360.00' in page.locator('#reservation-review').inner_text(),label+' later return valid');ck(fixture.estimates[-1]['legs'][0]['time']=='22:07' and fixture.estimates[-1]['legs'][1]['time']=='22:08',label+' exact-minute pickup and return retained')
   page.locator('#return-date').fill('2027-01-03');page.locator('#return-time').fill('00:00');page.locator('#submit-button').click()
   page.locator('#reservation-review').wait_for(state='visible');ck(fixture.estimates[-1]['legs'][1]['time']=='00:00',label+' next-day midnight valid')
   ck(not fixture.requests,label+' no submit before review')
   page.close()
 b.close()
srv.shutdown()
(reports/'timing.json').write_text(json.dumps({'passed':len(checks),'checks':checks},indent=2),encoding='utf-8')
print('PASS',len(checks),'time boundary checks across both entry paths and three traveler timezones')
