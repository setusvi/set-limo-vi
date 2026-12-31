"""Independent deliberately synthetic API oracle. Never reaches a provider."""
import json, hashlib
from urllib.parse import urlsplit
ORIGIN='https://set-public-ci.example.invalid'
class Fixture:
 def __init__(self,page,base):
  self.requests=[];self.estimates=[];self.commits={};self.lost=False;self.bad_rate=False
  self.base=base;page.context.route('**/*',self.route)
 def route(self,r):
  req=r.request;u=urlsplit(req.url)
  if req.url==self.base+'/booking-config.js':
   return r.fulfill(content_type='application/javascript',body='window.SET_BOOKING_PUBLIC_CONFIG='+json.dumps({'apiOrigin':ORIGIN,'siteKey':'fixture-only'})+';')
  if req.url.startswith(self.base+'/') and req.method=='GET':return r.continue_()
  if u.hostname=='challenges.cloudflare.com' and u.path=='/turnstile/v0/api.js':
   return r.fulfill(content_type='application/javascript',body="""window.turnstile={render(root,opt){window._fixtureChallenge=opt;return 1},execute(){let o=window._fixtureChallenge;setTimeout(()=>{if(window._qaFailVerification){window._qaFailVerification=false;o['error-callback']()}else o.callback('fixture-'+o.cData)},5)},remove(){}};""")
  if u.scheme+'://'+u.netloc != ORIGIN:return r.abort()
  cors={'access-control-allow-origin':'*','access-control-allow-methods':'POST, OPTIONS','access-control-allow-headers':'Content-Type'}
  def answer(v,status=200):return r.fulfill(status=status,headers=cors,content_type='application/json',body=json.dumps(v))
  if req.method=='OPTIONS':return answer({})
  assert req.method=='POST'
  body=req.post_data_json; x=body['request']; h=x['homepage']
  # Fixed independent oracle for the explicit scenarios exercised here.
  assert x['verifiedDetails'] is True and 1<=x['partySize']<=100
  assert len(x['legs'])==(2 if h['roundTrip'] else 1)
  route={h['pickupKey'],h['dropoffKey']}
  estimate=None
  if h['service']=='transfer' and not h['stopDetails'] and x['partySize']<=6:
   if route=={'red-hook','ritz-carlton-st-thomas'} and x['partySize']<=4:estimate=18000*len(x['legs'])
   elif 'cyril-e-king-airport' in route and len(route)==2 and route.intersection({'red-hook','westin-frenchmans-reef','ritz-carlton-st-thomas'}):
    ow=15000 if x['partySize']==1 else 17500 if x['partySize']<=4 else 20000
    estimate=ow*len(x['legs'])-(2500 if len(x['legs'])==2 else 0)
  if u.path=='/v1/public/estimate':
   self.estimates.append(x)
   assert set(body)=={'request'}
   if self.bad_rate:self.bad_rate=False;estimate=12345
   return answer({'estimate':None if estimate is None else {'totalCents':estimate}})
  if u.path=='/v1/public/requests':
   assert set(body)=={'request','verificationToken'}
   assert body['verificationToken']=='fixture-'+x['requestId']
   self.requests.append(x)
   if x['requestId'] in self.commits:
    assert self.commits[x['requestId']][0]==x
   else:
    ref='WEB-'+hashlib.sha256(x['requestId'].encode()).hexdigest()[:16].upper()
    self.commits[x['requestId']]=(x,ref)
   if self.lost:self.lost=False;return r.abort('failed')
   return answer({'output':{'request':{'reference':self.commits[x['requestId']][1],'acceptance':'requested','estimate':estimate}}})
  raise AssertionError('Unexpected API operation '+u.path)
