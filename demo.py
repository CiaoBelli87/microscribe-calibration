import numpy as np
from scipy.optimize import least_squares
from core import *
def data():
    p=sample_factory(); names=list(PARAMS); actual=changed(p,[names[0],names[2]],[4.,.6]);rng=np.random.default_rng(6);records=[]
    for j,seed in enumerate([[.3,1.2,-1.2,.7,.6,0],[-.8,.9,-1.6,1.2,.4,0],[1.5,.4,-.8,-.7,1.2,0]]):
        center=fk(seed,actual)[0]
        for i in range(20):
            q0=np.array(seed[:5])+rng.normal(0,.7,5)
            sol=least_squares(lambda x: fk(np.r_[x,0.],actual)[0]-center,q0,max_nfev=90,gtol=1e-8)
            if np.linalg.norm(sol.fun)>.001:continue
            q=np.r_[sol.x,0.]; records.append(dict(kind='seat',target=f'P{j+1}',set='fit' if i<15 else 'check',q=q.tolist(),counts=None))
    return p,records
if __name__=='__main__':
    p,r=data(); names=list(PARAMS); _,report=fit_model(p,r,{},[names[0],names[2]]);print(report['corrections']);print('Fit rank',report['rank'],'of',report['parameters']); print('Check RMS',report['check_rms_before_mm'],report['check_rms_after_mm']);assert report['candidate_identifiable'];assert abs(report['corrections'][names[0]]-4)<.001;assert abs(report['corrections'][names[2]]-.6)<.001
