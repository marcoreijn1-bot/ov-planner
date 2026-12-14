from __future__ import annotations
import hmac, json, os, secrets, sqlite3, threading, time as time_module, urllib.request
from pathlib import Path
from datetime import datetime, date, time, timedelta
from functools import wraps
from zoneinfo import ZoneInfo
from icalendar import Calendar
import recurring_ical_events
from flask import Flask, jsonify, render_template_string, request
from integrations import NSTrips, TransitousTrips, simulated_trips, weather_for_bike_window
from planner import calculate_alarm, scheduled_train_departure
ROOT=Path(__file__).resolve().parent; DATA=ROOT/'data'; DATA.mkdir(mode=0o700,exist_ok=True)
CFG_PATH = Path(os.environ.get('OV_PLANNER_CONFIG', str(ROOT/'config.json'))).expanduser()
CFG=json.loads(CFG_PATH.read_text()); TZ=ZoneInfo(CFG.get('timezone','Europe/Amsterdam')); DB=DATA/'planner.sqlite3'; app=Flask(__name__)
SETTINGS_FILE=DATA/'settings.json'; TOKEN_FILE=DATA/'mobile-token'; REFRESH_LOCK=threading.Lock()
DEFAULT_SETTINGS={'calendar_poll_minutes':15,'bike_minutes':30,'rain_probability_percent':40,'rain_mm':0.1,'sleep_hours':9,'sleep_latency_minutes':0,'arrival_margin_minutes':5,'evening_lead_minutes':20,'reserve_wake':'06:45','active_weekdays':[0,1,2,3,4],'transit_provider':'simulated','alarm_sync_enabled':False}
def get_settings():
 s=dict(DEFAULT_SETTINGS)
 try:
  x=json.loads(SETTINGS_FILE.read_text()); s.update({k:v for k,v in x.items() if k in s})
 except (OSError,ValueError,TypeError): pass
 return s
def ensure_mobile_token():
 if not TOKEN_FILE.exists():
  try:
   fd=os.open(TOKEN_FILE,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   with os.fdopen(fd,'w') as f: f.write(secrets.token_urlsafe(32)+'\n')
  except FileExistsError: pass
 os.chmod(TOKEN_FILE,0o600)
def require_token(fn):
 @wraps(fn)
 def wrapped(*a,**kw):
  try: expected=TOKEN_FILE.read_text().strip()
  except OSError: expected=''
  header=request.headers.get('Authorization',''); supplied=header[7:] if header.lower().startswith('bearer ') else ''
  if not expected or not supplied or not hmac.compare_digest(expected,supplied): return jsonify({'error':'unauthorized'}),401
  return fn(*a,**kw)
 return wrapped
def atomic_json(path,data):
 tmp=path.with_suffix(path.suffix+'.tmp'); fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,'w') as f: json.dump(data,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
 os.replace(tmp,path); os.chmod(path,0o600)
HTML='''<!doctype html><html lang="nl"><meta name="viewport" content="width=device-width,initial-scale=1"><meta charset="utf-8"><title>OV-slaapplanner</title><style>body{font:16px system-ui;max-width:950px;margin:auto;padding:1em;background:#eef3f8;color:#17233a}h1{color:#193c70}.bar{display:flex;gap:.5em;flex-wrap:wrap}button{padding:.7em 1em;border:0;border-radius:9px;background:#193c70;color:white;font:inherit}.card{background:white;border-radius:14px;padding:1em;margin:1em 0;box-shadow:0 2px 8px #0001}.muted{color:#526179}.hidden{display:none}label{display:block;margin:.7em 0}input,select{font:inherit;padding:.5em}pre{white-space:pre-wrap;overflow-wrap:anywhere}@media(max-width:600px){body{padding:.5em}}</style><h1>OV-slaapplanner</h1><p class="muted">Gesimuleerde reizen zijn geen werkelijk reisadvies. Alarmen zijn uitgeschakeld.</p><div id="login" class="card"><label>Synchronisatiesleutel <input id="token" type="password" autocomplete="current-password"></label><button id="unlock">Ontgrendel</button></div><div id="app" class="hidden"><div class="bar"><button data-tab="week">Week</button><button data-tab="settings">Instellingen</button><button data-tab="history">Historie</button><button data-tab="status">Systeemstatus</button></div><section id="week" class="tab card"><h2>Weekoverzicht en reisadvies</h2><div id="days"></div><button id="refresh">Herberekenen</button></section><section id="settings" class="tab card hidden"><h2>Instellingen</h2><form id="form"><label>Slaapuren <input name="sleep_hours" type="number" min="4" max="12" step=".25"></label><label>Fietstijd minuten <input name="bike_minutes" type="number" min="5" max="120"></label><label>Regenkansdrempel % <input name="rain_probability_percent" type="number" min="0" max="100"></label><label>Neerslagdrempel mm <input name="rain_mm" type="number" min="0" max="50" step=".1"></label><label>Aankomstspeling minuten <input name="arrival_margin_minutes" type="number" min="0" max="90"></label><label>Reisbron <select name="transit_provider"><option>simulated</option><option>ns</option><option>transitous</option></select></label><p>Lokale Android-wekkers zijn standaard uit; eerst Pixel-acceptatietests.</p><button>Opslaan</button></form></section><section id="history" class="tab card hidden"><h2>Historie</h2><div id="hist"></div></section><section id="status" class="tab card hidden"><h2>Systeemstatus</h2><pre id="sys"></pre></section></div><div id="msg" role="status"></div><script>
const K='ov-slaapplanner-token', $=s=>document.querySelector(s);let token=localStorage.getItem(K)||'';$('#token').value=token;
const api=async(u,o={})=>{o.headers={...(o.headers||{}),Authorization:'Bearer '+token};if(o.body)o.headers['Content-Type']='application/json';let r=await fetch(u,o);if(!r.ok)throw Error('HTTP '+r.status);return r.json()};
function tab(id){document.querySelectorAll('.tab').forEach(e=>e.classList.toggle('hidden',e.id!==id))}
async function load(){try{let x=await api('/api/plan');$('#login').classList.add('hidden');$('#app').classList.remove('hidden');let d=$('#days');d.replaceChildren();for(let day of x.days){let c=document.createElement('article');c.className='card';let h=document.createElement('h3');h.textContent=day.date+' — '+day.classification;c.append(h);for(let e of day.events){let p=document.createElement('p');p.textContent=e.start.slice(11,16)+' '+e.summary;c.append(p)}if(day.travel){let p=document.createElement('p');p.textContent=day.travel.provider+': '+day.travel.status+'; '+(day.travel.warning||'');c.append(p);if(day.travel.trips?.[0]){let t=document.createElement('p');t.textContent='Vertrek '+(day.travel.trips[0].departure||'?')+' · aankomst '+(day.travel.trips[0].arrival||'?');c.append(t)}}if(day.weather){let p=document.createElement('p');p.textContent='Weer '+day.weather.status+' · regen '+(day.weather.rain_expected?'verwacht':'niet verwacht')+' · '+day.weather.route;c.append(p)}if(day.alarm){let p=document.createElement('p');p.textContent='Aanbevolen wekker '+day.alarm.wake+' (niet geactiveerd)';c.append(p)}d.append(c)}let s=await api('/api/settings');for(let [k,v] of Object.entries(s)){let el=$(`[name="${k}"]`);if(el)el.value=v}let hist=await api('/api/history');$('#hist').textContent=hist.history.map(x=>x.checked_at).join('\\n');$('#sys').textContent=JSON.stringify(await api('/api/status'),null,2)}catch(e){token='';localStorage.removeItem(K);$('#login').classList.remove('hidden');$('#app').classList.add('hidden');$('#msg').textContent='Niet geautoriseerd of planner niet beschikbaar.'}}
$('#unlock').onclick=()=>{token=$('#token').value.trim();localStorage.setItem(K,token);load()};document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>tab(b.dataset.tab));$('#refresh').onclick=async()=>{await api('/api/recalculate',{method:'POST'});load()};$('#form').onsubmit=async e=>{e.preventDefault();let x=Object.fromEntries(new FormData(e.target));for(let k of ['sleep_hours','bike_minutes','rain_probability_percent','rain_mm','arrival_margin_minutes'])x[k]=Number(x[k]);await api('/api/settings',{method:'POST',body:JSON.stringify(x)});$('#msg').textContent='Instellingen opgeslagen';load()};if(token)load();
</script></html>'''
HTML = HTML.replace('</html>', '<footer class="muted">Routegegevens: <a href="https://transitous.org/sources/">Transitous data sources</a> · © OpenStreetMap contributors (<a href="https://www.openstreetmap.org/copyright">attribution</a>). Transitous is community-operated and best-effort.</footer></html>')
def db():
 c=sqlite3.connect(DB,timeout=15); c.execute('PRAGMA busy_timeout=15000'); c.row_factory=sqlite3.Row
 c.execute('CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY, checked_at TEXT, source TEXT, status TEXT, event_count INTEGER, error TEXT)')
 c.execute('CREATE TABLE IF NOT EXISTS plan_history (id INTEGER PRIMARY KEY, checked_at TEXT, payload TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS weather_cache(cache_key TEXT PRIMARY KEY,checked_at TEXT,payload TEXT NOT NULL)'); c.commit(); return c
def load_events(source,url,now,end):
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'OV-Slaapplanner/0.1 (personal, noncommercial)'})
  with urllib.request.urlopen(req,timeout=25) as r: data=r.read(2_000_000); status=r.status
  cal=Calendar.from_ical(data)
  if cal.name!='VCALENDAR': raise ValueError('invalid iCalendar')
  items=recurring_ical_events.of(cal).between(now.replace(tzinfo=None),end.replace(tzinfo=None)); events=[]
  for ev in items:
   if str(ev.get('status','CONFIRMED')).upper()=='CANCELLED': continue
   raw=ev.get('dtstart'); val=raw.dt if raw else None
   if val is None: continue
   start=datetime.combine(val,time.min,tzinfo=TZ) if isinstance(val,date) and not isinstance(val,datetime) else val
   if start.tzinfo is None: start=start.replace(tzinfo=TZ)
   events.append({'source':source,'summary':str(ev.get('summary','(zonder titel)')),'start':start.isoformat(),'date':start.date().isoformat(),'location':str(ev.get('location','')),'all_day':not isinstance(val,datetime),'status':'CONFIRMED','url':str(ev.get('url',''))})
  return {'status':f'HTTP {status}, geldig VCALENDAR','events':events,'error':None}
 except Exception as e:
  # Exception text can contain secret URL; keep only exception class.
  return {'status':'fout / gegevens niet beschikbaar','events':[],'error':type(e).__name__}
def explicit_free(e):
 if not e['all_day']: return False
 title=(e.get('summary','')+' '+e.get('location','')).casefold()
 return any(term in title for term in ('vrij','vrije dag','vakantie','verlof','geen werk'))
def virtual_event(e):
 text=(e.get('summary','')+' '+e.get('location','')).casefold()
 return any(term in text for term in ('online','teams','zoom','webinar','afstandsonderwijs'))
def cached_provider_call(cache_key, ttl_seconds, fetch):
    """Persistent TTL cache; cache successful answers only, never failures."""
    with db() as c:
        c.execute('CREATE TABLE IF NOT EXISTS provider_cache(cache_key TEXT PRIMARY KEY,checked_at TEXT,payload TEXT NOT NULL)')
        row=c.execute('SELECT checked_at,payload FROM provider_cache WHERE cache_key=?',(cache_key,)).fetchone()
    if row:
        try:
            if datetime.now(TZ)-datetime.fromisoformat(row[0])<timedelta(seconds=ttl_seconds):
                return json.loads(row[1])
        except (ValueError,TypeError): pass
    result=fetch()
    # Cache errors as well as successes for this TTL to avoid hammering a flaky
    # provider; the result remains visibly an error and planning fails safe.
    with db() as c:
        c.execute('INSERT OR REPLACE INTO provider_cache VALUES(?,?,?)',(cache_key,datetime.now(TZ).isoformat(),json.dumps(result,ensure_ascii=False)))
        c.commit()
    return result

def trip_advice(provider, arrive):
 if provider=='ns':
  locations=CFG.get('locations',{})
  home=locations.get('home',(52.0,5.0)); destination=locations.get('destination',(52.01,5.01))
  r=cached_provider_call('ns:'+json.dumps([home,destination,arrive.isoformat()]),1800,lambda:NSTrips().trips(*home,*destination,arrive))
  payload=r.get('payload',{}); trips=payload.get('trips',[]) if isinstance(payload,dict) else []
  return {'provider':'NS','status':r['status'],'trips':trips[:3] if r['status']=='ok' else [],'warning':None if r['status']=='ok' else 'Geen bevestigd live reisadvies.'}
 if provider=='transitous':
  if os.environ.get('TRANSITOUS_PROJECT_PUBLISHED','').lower() not in ('1','true','yes'):
   return {'provider':'Transitous','status':'blocked_usage_policy','trips':[],'warning':'Open-source publicatie vereist vóór live gebruik.'}
  locations=CFG.get('locations',{})
  home=locations.get('home',(52.0,5.0)); destination=locations.get('destination',(52.01,5.01))
  r=cached_provider_call('transitous:'+json.dumps([home,destination,arrive.isoformat()]),1800,lambda:TransitousTrips().trips(*home,*destination,arrive))
  trips=[]
  for t in r.get('payload',{}).get('itineraries',[])[:3]:
   legs=t.get('legs',[])
   departure=scheduled_train_departure(legs).isoformat() if legs else None
   trips.append({'departure':departure,'arrival':legs[-1].get('to',{}).get('arrival') if legs else None,'duration_minutes':round(t.get('duration',0)/60),'transfers':t.get('transfers'),'legs':legs})
  return {'provider':'Transitous','status':r['status'],'trips':trips,'warning':None if trips else 'Geen bevestigd live reisadvies.'}
 sim=simulated_trips(arrive)
 return {'provider':'Gesimuleerd','status':'simulated','trips':sim['trips'],'warning':sim['trips'][0]['warning']}

def build_plan(days=14):
 if not REFRESH_LOCK.acquire(blocking=False): return latest_plan() or {'status':'refresh_in_progress','days':[]}
 try:
  settings=get_settings(); provider=settings.get('transit_provider','simulated'); now=datetime.now(TZ); end=now+timedelta(days=days)
  results={k:load_events(k,u,now,end) for k,u in CFG['calendar_sources'].items()}
  with db() as c:
   for k,r in results.items(): c.execute('INSERT INTO snapshots(checked_at,source,status,event_count,error) VALUES(?,?,?,?,?)',(now.isoformat(),k,r['status'],len(r['events']),r['error']))
   c.commit()
  out=[]
  for i in range(days+1):
   d=now.date()+timedelta(days=i)
   if d.weekday()>4: continue
   by={k:[e for e in r['events'] if e['date']==d.isoformat()] for k,r in results.items()}
   if any(r['error'] for r in results.values()): cls='agenda fout'
   else:
    u=by.get('university',[]); s=by.get('stage',[]); f=[e for e in by.get('free',[]) if explicit_free(e)]; physical=[e for e in u if not virtual_event(e)]
    cls='conflict' if (f and (u or s)) or (physical and s) else 'online' if u and not physical and not s else 'universiteit' if physical else 'stage' if s else 'vrij' if f else 'ontbrekende planning'
   ev=by.get('university',[])+by.get('stage',[])+by.get('free',[]); item={'date':d.isoformat(),'classification':cls,'events':sorted(ev,key=lambda e:e['start']),'travel':None,'weather':None,'alarm':None}
   physical=[e for e in ev if not e['all_day'] and not virtual_event(e)]
   if physical and cls in ('universiteit','stage','both'):
    first=min(physical,key=lambda e:e['start']); arrive=datetime.fromisoformat(first['start'])-timedelta(minutes=settings['arrival_margin_minutes'])
    item['travel']=trip_advice(provider,arrive)
    try:
     dep=datetime.fromisoformat(item['travel']['trips'][0]['departure'].replace('Z','+00:00')).astimezone(TZ)
     key=dep.isoformat(); cached=None
     with db() as c:
      row=c.execute('SELECT checked_at,payload FROM weather_cache WHERE cache_key=?',(key,)).fetchone()
      if row and datetime.now(TZ)-datetime.fromisoformat(row[0])<timedelta(minutes=30): cached=json.loads(row[1])
     weather=cached or weather_for_bike_window(dep,settings['bike_minutes'],settings['rain_probability_percent'],settings['rain_mm'])
     if not cached:
      with db() as c: c.execute('CREATE TABLE IF NOT EXISTS weather_cache(cache_key TEXT PRIMARY KEY,checked_at TEXT,payload TEXT NOT NULL)'); c.execute('INSERT OR REPLACE INTO weather_cache VALUES(?,?,?)',(key,datetime.now(TZ).isoformat(),json.dumps(weather))); c.commit()
     item['weather']=weather; p=calculate_alarm(dep,weather.get('rain_expected',True),settings['sleep_hours'],settings['sleep_latency_minutes'],settings['evening_lead_minutes'])
     item['alarm']={k:v.isoformat() if isinstance(v,datetime) else v for k,v in p.__dict__.items()}
    except (ValueError,TypeError,KeyError,IndexError): item['weather']={'status':'unknown','rain_expected':True,'reason':'no_trip_departure'}
   out.append(item)
  result={'checked_at':now.isoformat(),'sources':[{'name':k,'status':r['status'],'events':len(r['events']),'error':r['error']} for k,r in results.items()],'days':out,'alarm_activation_enabled':False,'transit_provider':provider,'simulation_notice':'Gesimuleerde data is geen werkelijk reisadvies.'}
  with db() as c:
   c.execute('INSERT INTO plan_history(checked_at,payload) VALUES(?,?)',(now.isoformat(),json.dumps(result,ensure_ascii=False)))
   c.execute('DELETE FROM plan_history WHERE id NOT IN (SELECT id FROM plan_history ORDER BY id DESC LIMIT 1000)'); c.commit()
  return result
 finally: REFRESH_LOCK.release()

def latest_plan():
 try:
  with db() as c: row=c.execute('SELECT payload FROM plan_history ORDER BY id DESC LIMIT 1').fetchone()
  return json.loads(row[0]) if row else None
 except (sqlite3.Error,ValueError,OSError): return None
@app.get('/')
def index(): return render_template_string(HTML)
@app.get('/api/mobile/plan')
@require_token
def mobile_plan():
 latest=latest_plan()
 if not latest or not isinstance(latest.get('days'),list): return jsonify({'error':'plan_unavailable'}),503
 alarms=[]
 now=datetime.now(TZ)
 for day in latest.get('days',[]):
  alarm=day.get('alarm') or {}
  try:
   day_date=datetime.fromisoformat(day['date']).date()
   date_key=day.get('date',day_date.isoformat())
   if day.get('classification') in ('universiteit','stage','both'):
    evening=datetime.combine(day_date-timedelta(days=1),time(19,0),TZ)
    if evening>now: alarms.append({'id':f'evening:{date_key}','at':evening.isoformat(),'kind':'evening','message':'Controleer de reisplanning voor morgen; gebruik bij ontbrekend advies de veilige terugval.'})
  except (ValueError,TypeError,KeyError): continue
  wake=alarm.get('wake')
  if not wake: continue
  try:
   wake_dt=datetime.fromisoformat(wake)
   if wake_dt <= now: continue
   alarms.append({'id':f'wake:{date_key}','at':wake_dt.astimezone(TZ).isoformat(),'kind':'wake','message':'Tijd om op te staan voor je reis.'})
   weather=day.get('weather') or {}
   if weather.get('rain_expected'):
    alarms.append({'id':f'rain:{date_key}','at':wake_dt.astimezone(TZ).isoformat(),'kind':'rain_gear','message':'Verwachting op route: neem regenkleding mee.'})
   evening=datetime.combine(wake_dt.date()-timedelta(days=1),time(19,0),TZ)
   if evening>now: alarms.append({'id':f'evening:{date_key}','at':evening.isoformat(),'kind':'evening','message':'Controleer de reisplanning en weersverwachting voor morgen.'})
  except (ValueError,TypeError): continue
 return jsonify({'alarms':alarms,'replace':not any(s.get('error') for s in latest.get('sources',[])),'generated_at':now.isoformat(),'alarm_activation_enabled':False})
@app.post('/api/mobile/alarm-status')
@require_token
def mobile_alarm_status():
 try:
  body=request.get_json(force=True)
  allowed={'SYNC_CONFIRMED','FIRED','SYNC_FAILED'}
  if body.get('status') not in allowed: return jsonify({'error':'invalid_status'}),400
  with db() as c:
   c.execute('CREATE TABLE IF NOT EXISTS mobile_alarm_receipts(id INTEGER PRIMARY KEY,received_at TEXT NOT NULL,alarm_id TEXT,status TEXT NOT NULL,confirmed_ids TEXT NOT NULL)')
   c.execute('INSERT INTO mobile_alarm_receipts(received_at,alarm_id,status,confirmed_ids) VALUES(?,?,?,?)',(datetime.now(TZ).isoformat(),str(body.get('alarm_id') or '')[:120],body['status'],json.dumps(body.get('confirmed_ids',[])[:100])))
   c.commit()
  return jsonify({'accepted':True,'received_at':datetime.now(TZ).isoformat()}),200
 except (ValueError,TypeError,KeyError): return jsonify({'error':'invalid_payload'}),400
@app.get('/health')
def health(): return jsonify({'status':'ok','database':DB.exists()})
@app.get('/api/plan')
@require_token
def plan():
 cached=latest_plan(); poll=max(5,int(get_settings().get('calendar_poll_minutes',15)))
 if cached:
  try:
   if datetime.now(TZ)-datetime.fromisoformat(cached['checked_at'])<timedelta(minutes=poll): return jsonify(cached)
  except (KeyError,ValueError,TypeError): pass
 return jsonify(build_plan())
@app.post('/api/recalculate')
@require_token
def recalculate(): return jsonify(build_plan())
@app.get('/api/history')
@require_token
def history():
 with db() as c: rows=c.execute('SELECT checked_at,payload FROM plan_history ORDER BY id DESC LIMIT 50').fetchall()
 return jsonify({'history':[{'checked_at':r['checked_at'],'plan':json.loads(r['payload'])} for r in rows]})
@app.route('/api/settings',methods=['GET','POST'])
@require_token
def settings():
 if request.method=='GET': return jsonify(get_settings())
 payload=request.get_json(silent=True)
 if not isinstance(payload,dict): return jsonify({'error':'invalid_json'}),400
 saved=get_settings(); bounds={'calendar_poll_minutes':(5,1440),'bike_minutes':(5,120),'rain_probability_percent':(0,100),'rain_mm':(0,50),'sleep_hours':(4,12),'sleep_latency_minutes':(0,180),'arrival_margin_minutes':(0,90),'evening_lead_minutes':(0,180)}
 try:
  for k,(lo,hi) in bounds.items():
   if k in payload:
    n=float(payload[k])
    if not lo<=n<=hi: raise ValueError(k)
    saved[k]=int(n) if n.is_integer() else n
  if 'transit_provider' in payload:
   if payload['transit_provider'] not in ('simulated','ns','transitous'): raise ValueError('transit_provider')
   saved['transit_provider']=payload['transit_provider']
  if 'active_weekdays' in payload:
   x=payload['active_weekdays']
   if not isinstance(x,list) or any(type(v)!=int or v not in range(7) for v in x): raise ValueError('active_weekdays')
   saved['active_weekdays']=sorted(set(x))
  # Alarm sync stays false until device-level acceptance is complete.
  saved['alarm_sync_enabled']=False
 except (ValueError,TypeError,KeyError): return jsonify({'error':'invalid_setting'}),400
 atomic_json(SETTINGS_FILE,saved); return jsonify(saved)
@app.get('/api/status')
@require_token
def status():
 with db() as c: rows=c.execute('SELECT checked_at,source,status,event_count,error FROM snapshots ORDER BY id DESC LIMIT 30').fetchall()
 latest=latest_plan()
 return jsonify({'recent_checks':[dict(zip(('checked_at','source','status','events','error'),r)) for r in rows], 'database':DB.name,'database_exists':DB.exists(),'sync_token_configured':bool(TOKEN_FILE.exists()),'alarm_activation_enabled':False,'service_active':False,'last_plan':latest.get('checked_at') if latest else None})

def refresh_loop():
 import time as _time
 while True:
  try: build_plan()
  except Exception: pass
  _time.sleep(900)
if __name__=='__main__':
 import threading
 ensure_mobile_token()
 threading.Thread(target=refresh_loop,daemon=True,name='calendar-refresh').start()
 app.run(host=os.environ.get('PLANNER_BIND','127.0.0.1'),port=int(os.environ.get('PORT','3010')),debug=False,use_reloader=False)
