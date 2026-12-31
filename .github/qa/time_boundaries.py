from pathlib import Path
from qa_common import root, reports, launch
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from datetime import datetime,timezone
import json
q=root
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(q)));Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
checks=[]
def ck(v,label):assert v,label;checks.append(label)
with sync_playwright() as w:
 b=launch(w)
 for tz in ('America/St_Thomas','America/Los_Angeles','Asia/Tokyo'):
  page=b.new_page(viewport={'width':390,'height':900},timezone_id=tz)
  page.clock.install(time=datetime(2027,1,2,2,0,tzinfo=timezone.utc))
  page.context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base+'/') and r.request.method=='GET' else r.abort())
  page.goto(base+'/booking.html')
  ck(page.locator('#date').get_attribute('min')=='2027-01-01',tz+' alternate uses Virgin Islands date')
  for k,v in {'#name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid','#date':'2027-01-01'}.items(): page.locator(k).fill(v)
  for k,v in {'#time':'9:45 PM','#pickup':'Red Hook Ferry Terminal','#dropoff':'The Ritz-Carlton, St. Thomas','#passengers':'2','#roundtrip':'no'}.items():page.locator(k).select_option(v)
  ck(page.locator('#schedule-warning').is_visible() and 'future pickup' in page.locator('#schedule-warning').inner_text() and not page.locator('#reviewBtn').is_visible(),tz+' past pickup rejected')
  page.locator('#time').select_option('10:15 PM')
  ck(page.locator('#reviewBtn').is_visible() and not page.locator('#schedule-warning').is_visible(),tz+' later pickup allowed')
  page.locator('#roundtrip').select_option('yes')
  page.locator('#returnDate').fill('2027-01-01')
  for k,v in {'#returnPickup':'The Ritz-Carlton, St. Thomas','#returnDropoff':'Red Hook Ferry Terminal','#returnTime':'10:00 PM'}.items():page.locator(k).select_option(v)
  ck('after pickup' in page.locator('#schedule-warning').inner_text() and not page.locator('#reviewBtn').is_visible(),tz+' earlier return rejected')
  page.locator('#returnTime').select_option('10:15 PM')
  ck(not page.locator('#reviewBtn').is_visible(),tz+' equal return rejected')
  page.locator('#returnTime').select_option('10:30 PM')
  ck(page.locator('#reviewBtn').is_visible() and not page.locator('#schedule-warning').is_visible(),tz+' later return accepted')
  page.locator('#returnDate').fill('2027-01-02');page.locator('#returnTime').select_option('12:00 AM')
  ck(page.locator('#reviewBtn').is_visible(),tz+' next-day midnight valid')
  page.locator('#reviewBtn').click()
  ck(page.locator('#reviewPanel').is_visible(),tz+' valid trip review works')
  page.goto(base+'/index.html')
  ck(page.locator('#booking-date').get_attribute('min')=='2027-01-01',tz+' main uses Virgin Islands date')
  dialogs=[];page.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
  for k,v in {'#booking-date':'2027-01-01','#full-name':'TEST ONLY','#phone':'2025550101','#email':'case@example.invalid'}.items():page.locator(k).fill(v)
  for k,v in {'#booking-time':'21:45','#service-type':'transfer','#pickup':'red-hook','#dropoff':'ritz-carlton-st-thomas','#number-of-passengers':'2'}.items():page.locator(k).select_option(v)
  page.locator('#submit-button').click()
  ck(any('future time' in x for x in dialogs) and page.locator('#reservation-review').is_hidden(),tz+' main past pickup rejected')
  page.locator('#booking-time').select_option('22:15')
  page.locator('#round-trip').check(force=True);page.locator('#return-date').fill('2027-01-01');page.locator('#return-time').select_option('22:00')
  page.locator('#submit-button').click()
  ck(any('Return trip must be after' in x for x in dialogs) and page.locator('#reservation-review').is_hidden(),tz+' main earlier return rejected')
  page.locator('#return-time').select_option('22:30');page.locator('#submit-button').click()
  ck(page.locator('#reservation-review').is_visible(),tz+' main valid review')
  page.close()
 b.close()
srv.shutdown()
(reports/'timing.json').write_text(json.dumps({'passed':len(checks),'checks':checks},indent=2),encoding='utf-8')
print('PASS',len(checks),'time boundary checks across three traveler timezones')

