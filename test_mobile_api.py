import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import server

class MobileApiTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
  root=Path(self.tmp.name)
  self.token_file=root/'token'; self.token_file.write_text('unit-test-token')
  self.patches=[patch.object(server,'TOKEN_FILE',self.token_file),patch.object(server,'DB',root/'state.sqlite3'),
                patch.object(server,'latest_plan',return_value={'days':[{'date':'2099-12-14','classification':'universiteit','alarm':{'wake':'2099-12-14T06:42:00+01:00'},'weather':{'rain_expected':True}}]})]
  for p in self.patches:p.start(); self.addCleanup(p.stop)
  self.client=server.app.test_client()
 def test_mobile_plan_requires_auth_and_returns_alarm_types(self):
  self.assertEqual(self.client.get('/api/mobile/plan').status_code,401)
  r=self.client.get('/api/mobile/plan',headers={'Authorization':'Bearer unit-test-token'})
  self.assertEqual(r.status_code,200)
  alarms=r.get_json()['alarms']; self.assertEqual({a['kind'] for a in alarms},{'wake','rain_gear','evening'})
  self.assertTrue(any(a['at'].endswith('19:00:00+01:00') for a in alarms))
 def test_status_receipt_is_persisted_after_authentication(self):
  r=self.client.post('/api/mobile/alarm-status',json={'status':'SYNC_CONFIRMED','confirmed_ids':['wake:2099-12-14']},headers={'Authorization':'Bearer unit-test-token'})
  self.assertEqual(r.status_code,200); self.assertTrue(r.get_json()['accepted'])
  with server.db() as c:
   row=c.execute('SELECT status,confirmed_ids FROM mobile_alarm_receipts').fetchone()
  self.assertEqual(row[0],'SYNC_CONFIRMED'); self.assertIn('wake:2099-12-14',row[1])
if __name__=='__main__':unittest.main()
