import unittest
from midi_events import timeline,preview
from autosampler import Plan
class MidiTests(unittest.TestCase):
 def test_timeline(self):
  e,t=timeline(Plan(low=60,high=60),{'name':'short','keyswitch':24,'cc':[[7,100]]});self.assertEqual([x[3] for x in e if x[1]==0],[24,60]);self.assertEqual(e[-1][4],8192);self.assertGreater(t,e[-1][0])
 def test_overlap(self):
  with self.assertRaises(ValueError):timeline(Plan(),{'name':'bad','keyswitch':48})
 def test_native(self):
  r=preview({'plan':{'low':60,'high':60},'mod':127});n=[x for x in r['events'] if x['kind'].startswith('note')];self.assertEqual(n[0]['note_id'],n[1]['note_id']);self.assertEqual(n[0]['offset'],n[0]['frame']%512);self.assertAlmostEqual(n[0]['normalized'],100/127);self.assertFalse(r['audio_rendered'])
