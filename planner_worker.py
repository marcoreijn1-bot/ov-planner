"""Deterministic, persistent scheduler; intentionally not auto-started.

Run `python planner_worker.py --once` from an authorized system scheduler.
Normal cycles poll calendars every 15 minutes; provider calls are cached in
SQLite for 30 minutes. At 19:00 local time one deduplicated reminder is written
into a durable outbox. Delivery is deliberately not configured here.
"""
from __future__ import annotations
import argparse, json, sqlite3, time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parent
DB=ROOT/'data'/'planner.sqlite3'
TZ=ZoneInfo('Europe/Amsterdam')
CALENDAR_INTERVAL=timedelta(minutes=15)
TRANSIT_INTERVAL=timedelta(minutes=30)
WEATHER_INTERVAL=timedelta(minutes=30)

def conn():
    DB.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=15)
    c.execute('PRAGMA busy_timeout=15000')
    c.execute('''CREATE TABLE IF NOT EXISTS worker_state(
      name TEXT PRIMARY KEY, completed_at TEXT NOT NULL, result_hash TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS notification_outbox(
      dedupe_key TEXT PRIMARY KEY, created_at TEXT NOT NULL,
      kind TEXT NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL)''')
    c.commit()
    return c

def due(name, now, interval):
    with conn() as c:
        row=c.execute('SELECT completed_at FROM worker_state WHERE name=?',(name,)).fetchone()
    if not row: return True
    try: return now-datetime.fromisoformat(row[0]) >= interval
    except ValueError: return True

def mark_done(name, now, digest=None):
    with conn() as c:
        c.execute('INSERT INTO worker_state VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET completed_at=excluded.completed_at,result_hash=excluded.result_hash',
                  (name,now.isoformat(),digest))
        c.commit()

def prepare_evening_notice(now, plan):
    """Persist once/day; no transport is attempted by this worker."""
    key=f"evening-plan:{now.date().isoformat()}"
    days=plan.get('days',[])
    day=next((x for x in days if x.get('date')==now.date().isoformat()),None)
    unsafe=(plan.get('status')=='unavailable' or any(s.get('error') for s in plan.get('sources',[]))
            or (day and day.get('travel') and day['travel'].get('status') not in ('ok','simulated')))
    available=bool(day and not unsafe)
    payload={'date':now.date().isoformat(),'status':'plan_available' if available else 'safe_fallback',
             'message':'Dagplanning klaar; controleer reisadvies en wektijd.' if available else 'Planning niet betrouwbaar beschikbaar; behoud je bestaande wekker en controleer handmatig.'}
    with conn() as c:
        c.execute('INSERT OR IGNORE INTO notification_outbox VALUES(?,?,?,?,?)',
                  (key,now.isoformat(),'evening_plan',json.dumps(payload,ensure_ascii=False),'prepared'))
        c.commit()
    return c.execute if False else payload

def cycle(now=None, build=None):
    now=(now or datetime.now(TZ)).astimezone(TZ)
    if build is None:
        from server import build_plan
        build=build_plan
    updated=False
    changed=False
    if due('calendar_plan',now,CALENDAR_INTERVAL):
        previous=None
        try:
            with conn() as c:
                r=c.execute('SELECT payload FROM plan_history ORDER BY id DESC LIMIT 1').fetchone()
            previous=json.loads(r[0]) if r else None
        except (sqlite3.Error,ValueError): pass
        try:
            result=build()
            changed=previous != result
            mark_done('calendar_plan',now)
            updated=True
        except Exception:
            # Keep last-good persisted plan; do not mark poll successful.
            try:
                with conn() as c: row=c.execute('SELECT payload FROM plan_history ORDER BY id DESC LIMIT 1').fetchone()
                result=json.loads(row[0]) if row else {'days':[]}
                result={**result,'status':'unavailable'}
            except (sqlite3.Error,ValueError): result={'days':[],'status':'unavailable'}
    else:
        try:
            with conn() as c: row=c.execute('SELECT payload FROM plan_history ORDER BY id DESC LIMIT 1').fetchone()
            result=json.loads(row[0]) if row else {'days':[],'status':'missing'}
        except (sqlite3.Error,ValueError): result={'days':[],'status':'unavailable'}
    if now.hour==19 and now.minute<15 and due('evening_notice:'+now.date().isoformat(),now,timedelta(days=1)):
        prepare_evening_notice(now,result)
        mark_done('evening_notice:'+now.date().isoformat(),now)
    return {'checked_at':now.isoformat(),'plan_updated':updated,
            'plan_changed':changed,'notification_prepared':now.hour==19 and now.minute<15 and due('evening_notice:'+now.date().isoformat(),now,timedelta(days=1)) is False}

def run_forever():
    while True:
        try: cycle()
        except Exception:
            # Keep persisted last-good plan/outbox untouched; retry on next minute.
            pass
        time.sleep(60)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--once',action='store_true'); a=ap.parse_args()
    if a.once: print(json.dumps(cycle(),ensure_ascii=False))
    else: run_forever()
