import unittest,json
from pathlib import Path
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
import numpy as np
from core import *
from demo import data
FACES=json.loads((Path(__file__).resolve().parents[1]/'assets'/'faces.json').read_text(encoding='utf-8'))
class Test(unittest.TestCase):
    def test_packet(self):
        p=sample_factory();self.assertEqual(p['limits'],[16383,16383,8191,4095,4095,0]);self.assertAlmostEqual(p['A'][2],260.477);self.assertAlmostEqual(p['D'][3],235.3564);self.assertEqual(decode_frame(bytes.fromhex('83 00 00 01 30 5b 35 53 20 03 18 7a 00 00'))[0],[1,6235,6867,4099,3194,0]);self.assertAlmostEqual(angles([16384,0,0,0,0,0],p)[0],0);self.assertRaises(ValueError,decode_frame,b'\x83\x80'+b'\0'*12)
    def test_seats(self):
        p,r=data();n=list(PARAMS);_,rep=fit_model(p,r,FACES,[n[0],n[2]]);self.assertTrue(rep['candidate_identifiable']);self.assertAlmostEqual(rep['corrections'][n[0]],4,places=4);self.assertAlmostEqual(rep['corrections'][n[2]],.6,places=4);self.assertLess(rep['check_rms_after_mm'],.001)
    def test_degenerate(self):
        p=sample_factory();n=list(PARAMS);r=[dict(kind='seat',target='P1',set='fit',q=[0]*6) for _ in range(15)];_,rep=fit_model(p,r,FACES,[n[0]]);self.assertFalse(rep['candidate_identifiable'])
    def test_cube(self):
        p=sample_factory();n=list(PARAMS);actual=changed(p,[n[0],n[2]],[4,.6]);seed=np.array([.3,1.2,-1.2,.7,.6,0]);t=fk(seed,actual)[0];R=Rotation.from_euler('xyz',[.2,-.3,.5]).as_matrix();rng=np.random.default_rng(4);r=[]
        for face,f in FACES.items():
            normal=np.array(f['normal']);basis=np.linalg.svd(normal[None,:])[2][1:];
            for i in range(12):
                point=t+R@(normal*f['offset']+rng.uniform(-17,17,2)@basis);start=seed[:5]+rng.normal(0,.5,5);sol=least_squares(lambda x:fk(np.r_[x,0],actual)[0]-point,start,max_nfev=100,gtol=1e-9)
                if np.linalg.norm(sol.fun)<.001:r.append(dict(kind='face',target=face,set='fit' if i<9 else 'check',q=np.r_[sol.x,0].tolist()))
        _,rep=fit_model(p,r,FACES,[n[0],n[2]]);print('Cube test:',rep['corrections'],'check RMS:',rep['check_rms_after_mm']);self.assertTrue(rep['candidate_identifiable']);self.assertAlmostEqual(rep['corrections'][n[0]],4,places=3);self.assertAlmostEqual(rep['corrections'][n[2]],.6,places=3);self.assertLess(rep['check_rms_after_mm'],.001)
if __name__=='__main__':unittest.main()
