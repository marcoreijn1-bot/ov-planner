import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
import planner_worker as w

Z=ZoneInfo('Europe/Amsterdam')
class WorkerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.addCleanup(self.tmp.cleanup)
  self.p=Path(self.tmp.name)/'state.sqlite3'
  self.dbpatch=patch.object(w,'DB',self.p); self.dbpatch.start(); self.addCleanup(self.dbpatch.stop)
 def test_calendar_interval_persists_and_respects_15_minutes(self):
  now=datetime(2026,12,14,8,0,tzinfo=Z)
  self.assertTrue(w.due('calendar_plan',now,w.CALENDAR_INTERVAL))
  w.mark_done('calendar_plan',now)
  self.assertFalse(w.due('calendar_plan',now.replace(minute=14),w.CALENDAR_INTERVAL))
  self.assertTrue(w.due('calendar_plan',now.replace(minute=15),w.CALENDAR_INTERVAL))
 def test_transit_weather_intervals_are_30_minutes(self):
  self.assertEqual(w.TRANSIT_INTERVAL.total_seconds(),1800)
  self.assertEqual(w.WEATHER_INTERVAL.total_seconds(),1800)
  now=datetime(2026,12,14,8,0,tzinfo=Z)
  w.mark_done('provider',now)
  self.assertFalse(w.due('provider',now.replace(minute=29),w.TRANSIT_INTERVAL))
  self.assertTrue(w.due('provider',now.replace(minute=30),w.WEATHER_INTERVAL))
 def test_evening_notice_is_persisted_once_per_local_day(self):
  now=datetime(2026,12,14,19,0,tzinfo=Z)
  plan={'days':[{'date':'2026-12-14','classification':'universiteit'}]}
  w.prepare_evening_notice(now,plan); w.prepare_evening_notice(now,plan)
  with w.conn() as c:
   rows=c.execute('SELECT dedupe_key,status FROM notification_outbox').fetchall()
  self.assertEqual(len(rows),1)
  self.assertEqual(rows[0][0],'evening-plan:2026-12-14')
  self.assertEqual(rows[0][1],'prepared')
 def test_evening_fallback_keeps_existing_alarm_manual_action(self):
  result=w.prepare_evening_notice(datetime(2026,12,14,19,0,tzinfo=Z),{'days':[]})
  self.assertEqual(result['status'],'safe_fallback')
  self.assertIn('behoud je bestaande wekker',result['message'])
if __name__=='__main__': unittest.main()
