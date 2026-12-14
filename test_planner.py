import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from planner import calculate_alarm, scheduled_train_departure, university_target, stage_target, classify_day, fallback
Z=ZoneInfo('Europe/Amsterdam')
def dt(h,m=0,day=7): return datetime(2026,12,day,h,m,tzinfo=Z)
class PlannerTests(unittest.TestCase):
 def test_transit_departure_ignores_access_walk_and_normalizes_utc(self):
  legs=[{'mode':'WALK','from':{'departure':'2026-12-14T06:36:00Z'}},{'mode':'REGIONAL_RAIL','from':{'departure':'2026-12-14T06:37:00Z'}}]
  self.assertEqual(scheduled_train_departure(legs),datetime(2026,12,14,7,37,tzinfo=Z))
 def test_commute_alarm_exact_user_spec_for_train_departure(self):
  train=datetime(2026,12,14,7,37,tzinfo=Z)
  dry=calculate_alarm(train,False)
  wet=calculate_alarm(train,True)
  self.assertEqual(dry.leave_home,datetime(2026,12,14,7,7,tzinfo=Z))
  self.assertEqual(dry.wake,datetime(2026,12,14,6,42,tzinfo=Z))
  self.assertEqual(dry.bedtime,datetime(2026,12,13,21,42,tzinfo=Z))
  self.assertEqual(dry.evening_alarm,datetime(2026,12,13,21,22,tzinfo=Z))
  self.assertEqual(wet.wake,datetime(2026,12,14,6,32,tzinfo=Z))
  self.assertEqual(wet.bedtime,datetime(2026,12,13,21,32,tzinfo=Z))
  self.assertEqual(wet.evening_alarm,datetime(2026,12,13,21,12,tzinfo=Z))
 def test_utc_timestamp_converts_to_local_before_alarm_math(self):
  utc=datetime.fromisoformat('2026-12-14T06:37:00+00:00')
  p=calculate_alarm(utc.astimezone(Z),False)
  self.assertEqual(p.train_departure,datetime(2026,12,14,7,37,tzinfo=Z))
  self.assertEqual(p.wake,datetime(2026,12,14,6,42,tzinfo=Z))
 def test_dry(self):
  p=calculate_alarm(dt(7,45),False); self.assertEqual(p.wake,dt(6,50)); self.assertEqual(p.bedtime,dt(21,50,6)); self.assertEqual(p.evening_alarm,dt(21,30,6)); self.assertEqual(p.leave_home,dt(7,15))
 def test_rain(self):
  p=calculate_alarm(dt(7,45),True); self.assertEqual(p.wake,dt(6,40)); self.assertEqual(p.bedtime,dt(21,40,6)); self.assertEqual(p.evening_alarm,dt(21,20,6))
 def test_university_times(self):
  self.assertEqual(university_target(dt(8,30)),dt(8,25)); self.assertEqual(university_target(dt(13)),dt(8,25)); self.assertEqual(university_target(dt(8)),dt(7,55))
 def test_stage(self): self.assertEqual(stage_target(dt(9)),dt(8,55))
 def test_day_classification(self):
  self.assertEqual(classify_day([],[],False),'missing'); self.assertEqual(classify_day([],[],True),'free'); self.assertEqual(classify_day([1],[],True),'conflict'); self.assertEqual(classify_day([1],[1],False),'both'); self.assertEqual(classify_day([],[],True,['timeout']),'calendar_error')
 def test_fallback(self):
  p=fallback(dt(19)); self.assertEqual(p['wake'],dt(6,45,8)); self.assertEqual(p['bedtime'],dt(21,45,7)); self.assertEqual(p['evening_alarm'],dt(21,25,7))
 def test_dst_aware(self):
  p=calculate_alarm(datetime(2027,3,29,7,45,tzinfo=Z),False); self.assertEqual(p.wake.hour,6)
if __name__=='__main__': unittest.main()
