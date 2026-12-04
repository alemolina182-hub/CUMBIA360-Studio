import unittest,tempfile,json,hashlib,base64,subprocess,struct,zlib
from pathlib import Path
from drum_pipeline import capture_files,validate_drum
class Pipeline(unittest.TestCase):
 def test_capture_to_worker(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); p=root/'demo'/'normal'/'v100';p.mkdir(parents=True)
   raw=Path('drum_web/fixtures/44100.wav').read_bytes();zones=[]
   for i in range(16):
    name=f'{i}.wav';(p/name).write_bytes(raw);zones.append(dict(wav=name,root=36+i,sha256=hashlib.sha256(raw).hexdigest()))
   (p/'mapping.json').write_text(json.dumps(dict(zones=zones)));(root/'demo/layers.json').write_text(json.dumps(dict(complete=True,layers=[dict(articulation='normal',velocity=100)])))
   req=dict(session='demo',articulation='normal',velocity=99,action='list');self.assertEqual(len(capture_files(req,root)['zones']),16)
   req.update(action='fetch',indices=list(reversed(range(16))));result=capture_files(req,root);self.assertEqual(result['files'][0]['filename'],'15.wav')
   js="import {command} from './drum_web/worker.mjs';let s='';for await(let b of process.stdin)s+=b;let j=JSON.parse(s);await command({op:'add',files:j.files.map(f=>({...f,raw:Uint8Array.from(Buffer.from(f.raw,'base64'))}))});let b=await command({op:'export',name:'DRUMS'});console.log(JSON.stringify([Buffer.from(b.header).toString('base64'),Buffer.from(b.data).toString('base64')]));"
   h,d=map(base64.b64decode,json.loads(subprocess.check_output(['node','--input-type=module','-e',js],input=json.dumps(result).encode())));self.assertEqual(validate_drum(h,d)['zones'],16)
   for bad in [dict(indices=[0,0]),dict(indices=[16]),dict(session='../demo'),dict(articulation='../normal')]:
    with self.assertRaises(ValueError):capture_files(dict(req,**bad),root)
   (p/'0.wav').write_bytes(b'corrupt')
   with self.assertRaises(ValueError):capture_files(req,root)
   with self.assertRaises(ValueError):validate_drum(h,d[:-1])
   b=bytearray(h);b[59]=1
   with self.assertRaises(ValueError):validate_drum(b,d)
if __name__=='__main__':unittest.main()
