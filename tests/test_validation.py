import sys, types, unittest, re
from unittest.mock import patch
from pathlib import Path
import numpy as np
from core import *

# Replay the bytes from the user's trace, not a hand-written ideal response.
trace=Path(__file__).with_name('serial_trace.txt').read_text(encoding='utf-8')
responses={}; last=None
for part in re.split(r'(?=\[\d\d/\d\d/\d{4})',trace)[1:]:
    header,*lines=part.splitlines()
    bs=bytes.fromhex(' '.join(line.strip().split('   ')[0] for line in lines if re.match(r'^\s+[0-9a-f]{2} ',line)))
    if 'Written data' in header:last=bs
    elif 'Read data' in header and last is not None: responses.setdefault(last,bs)
responses[b'\x83']=responses[next(k for k in responses if k.startswith(b'\xcf'))][1:]
class Replay:
    def __init__(self, bad=None): self.buf=b'';self.writes=[];self.closed=False;self.bad=bad
    def reset_input_buffer(self):self.buf=b''
    def write(self,b):
        self.writes.append(b)
        self.buf+=self.bad[1] if self.bad and b==self.bad[0] else responses.get(b,b'\xc5' if b==b'\xc5' else b'')
        return len(b)
    def read(self,n):
        # Simulate fragmented serial replies.
        n=min(n,3);out,self.buf=self.buf[:n],self.buf[n:];return out
    def close(self):self.closed=True
class Validation(unittest.TestCase):
    def connect(self,port):
        return patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=lambda *a,**kw:port)})
    def test_serial_replay(self):
        port=Replay()
        with self.connect(port):arm=SerialArm('COM2',38400)
        self.assertEqual(arm.info['serial'],'41875');self.assertEqual(arm.p,sample_factory());self.assertEqual(arm.sample(),([1,6235,6867,4099,3194,0],0));arm.close()
        self.assertTrue(port.closed);self.assertEqual(port.writes[-1],b'\xc5');self.assertFalse(any(w==b'\xc2' for w in port.writes))
    def test_wrong_product_closes(self):
        port=Replay((b'BEGIN',b'OTHER\x00'))
        with self.connect(port),self.assertRaises(IOError):SerialArm('COM2',38400)
        self.assertTrue(port.closed)
    def test_wrong_format_closes(self):
        port=Replay((b'\xcd',b'\xcdFormat UNKNOWN\x00'))
        with self.connect(port),self.assertRaises(ValueError):SerialArm('COM2',38400)
        self.assertTrue(port.closed)
    def test_corrupt_frame_rejected(self):
        port=Replay((b'\x83',b'\x83\x80'+b'\0'*12))
        with self.connect(port):arm=SerialArm('COM2',38400)
        with self.assertRaises(ValueError):arm.sample()
        arm.close()
    def test_quantized_recovery(self):
        from demo import data
        p,rows=data();m=np.asarray(p['limits'])
        for r in rows:
            counts=np.rint(np.asarray(r['q'])*(m+1)/(2*np.pi)).astype(int)&m
            r['q']=angles(counts,p).tolist()
        names=list(PARAMS);_,rep=fit_model(p,rows,{},[names[0],names[2]])
        self.assertTrue(rep['candidate_identifiable']);self.assertAlmostEqual(rep['corrections'][names[0]],4,delta=.2);self.assertAlmostEqual(rep['corrections'][names[2]],.6,delta=.05);self.assertLess(rep['check_rms_after_mm'],.3);self.assertLess(rep['check_rms_after_mm'],rep['check_rms_before_mm'])
        print('Quantized:',rep['corrections'],'check RMS:',rep['check_rms_before_mm'],rep['check_rms_after_mm'])
    def test_independent_transform(self):
        # Independent composition Rx(alpha) Tx(A) Ry(beta at index 2) Rz(q) Tz(D).
        from scipy.spatial.transform import Rotation as R
        p=sample_factory();rng=np.random.default_rng(21)
        for q in rng.uniform(-np.pi,np.pi,(100,6)):
            q[5]=0;T=np.eye(4)
            def rot(axis,val):
                m=np.eye(4);m[:3,:3]=R.from_euler(axis,val).as_matrix();return m
            def trans(axis,val):
                m=np.eye(4);m[axis,3]=val;return m
            for i in range(6): T=T@rot('x',p['alpha'][i])@trans(0,p['A'][i])@rot('y',p['beta'][0] if i==2 else 0)@rot('z',q[i])@trans(2,p['D'][i])
            np.testing.assert_allclose(fk(q,p)[0],T[:3,3],atol=1e-10)
if __name__=='__main__':unittest.main()
