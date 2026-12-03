import unittest, tempfile, wave
from pathlib import Path
import numpy as np
from audio_capture import Capture
class Test(unittest.TestCase):
 def test_pcm(self):
  c=Capture(44100,2,1)
  try:
   c.callback(np.array([[-1,1],[.5,0]],dtype=np.float32),2,None,None); c.mark('note_on',note=60)
   with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'a.wav'; c.save(p)
    with wave.open(str(p),'rb') as w:
     self.assertEqual((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()),(2,3,44100,2)); self.assertEqual(w.readframes(2),bytes.fromhex('000080ffff7f000040000000'))
   self.assertEqual(c.report()['clipped_values'],2); self.assertAlmostEqual(c.report()['rms'],.75); self.assertEqual(c.events[0]['received_frames'],2)
  finally:c.close()
 def test_errors(self):
  for x,status in [(np.zeros((2,1)),'overflow'),(np.array([[float('nan')]]),None),(np.zeros((2,2)),None)]:
   c=Capture(channels=1)
   try:
    c.callback(x,len(x),None,status)
    with self.assertRaises(RuntimeError):c.save('unused.wav')
   finally:c.close()
 def test_limit(self):
  c=Capture(channels=1,max_seconds=.00001)
  try:
   c.callback(np.zeros((1,1)),1,None,None); self.assertTrue(c.errors)
  finally:c.close()
if __name__=='__main__':unittest.main()
