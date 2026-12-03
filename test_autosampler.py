import unittest
from autosampler import Plan,run
class Test(unittest.TestCase):
 def test_schedule(self):
  events=[]; waits=[]; p=Plan(low=48,high=61,step=6,channel=16)
  run(p,lambda k,**v:events.append((k,v)),waits.append)
  self.assertEqual(p.notes(),[48,54,60,61]);self.assertEqual(len(events),8);self.assertEqual(waits,[2,.5]*4)
  for i,n in enumerate(p.notes()):
   self.assertEqual(events[2*i],('note_on',dict(channel=15,note=n,velocity=100)))
   self.assertEqual(events[2*i+1],('note_off',dict(channel=15,note=n,velocity=0)))
 def test_interrupt(self):
  events=[]
  def stop(t):raise KeyboardInterrupt
  with self.assertRaises(KeyboardInterrupt):run(Plan(),lambda k,**v:events.append(k),stop)
  self.assertEqual(events,['note_on','note_off'])
 def test_invalid(self):
  for kw in [dict(velocity=0),dict(channel=17),dict(step=0),dict(hold=float('nan')),dict(low=90,high=80)]:
   with self.assertRaises(ValueError):Plan(**kw)
if __name__=='__main__':unittest.main()
