import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from server import explicit_free, virtual_event
Z=ZoneInfo('Europe/Amsterdam')
class CalendarInterpretationTests(unittest.TestCase):
 def event(self,title,all_day=True,location=''):
  return {'summary':title,'all_day':all_day,'location':location}
 def test_empty_day_not_free(self): self.assertFalse(explicit_free(self.event('(zonder titel)')))
 def test_explicit_free_requires_all_day(self): self.assertFalse(explicit_free(self.event('Vakantie',False)))
 def test_free_keywords(self): self.assertTrue(explicit_free(self.event('Vrije dag'))); self.assertTrue(explicit_free(self.event('Vakantie')))
 def test_online_detection(self): self.assertTrue(virtual_event(self.event('College via Teams',False)))
 def test_physical_not_online(self): self.assertFalse(virtual_event(self.event('Farmacologie',False,'David de Wiedgebouw')))
if __name__=='__main__': unittest.main()
