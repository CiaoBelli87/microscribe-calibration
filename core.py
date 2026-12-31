"""Host-side MicroScribe DH0.5 calibration. Lengths mm, angles radians."""
import struct, time, itertools
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

NAMES=['Base','Shoulder','Elbow','Wrist roll','Wrist pitch']
PARAMS={'A2 upper arm (mm)':('A',2,1,50), 'D3 lower arm (mm)':('D',3,1,50),
        'J2 shoulder zero (deg)':('zero',1,np.pi/180,15), 'J3 elbow zero (deg)':('zero',2,np.pi/180,15),
        'J4 wrist roll zero (deg)':('zero',3,np.pi/180,15),'J5 wrist pitch zero (deg)':('zero',4,np.pi/180,15),
        'Alpha2 elbow axis skew (deg)':('alpha',2,np.pi/180,10),'Beta elbow axis tilt (deg)':('beta',0,np.pi/180,10),
        'D5 stylus offset (mm)':('D',5,1,30)}

def factory(block, ext, maxes):
    if len(block)!=36 or len(ext) not in (0,2) or len(maxes)!=24: raise ValueError('Unexpected DH0.5 packet length')
    v=np.array(struct.unpack('>18h',block),float)
    limits=np.array(struct.unpack('>6H',maxes[12:24]),int)
    if any(limits[:5]<=0) or any((limits[:5] & (limits[:5]+1))!=0) or limits[5]!=0: raise ValueError('Unsupported encoder configuration (expected five active axes)')
    return dict(A=(v[6:12]*.0254).tolist(),D=(v[12:]*.0254).tolist(),alpha=(v[:6]*np.pi/32768).tolist(), beta=[struct.unpack('>h',ext)[0]*np.pi/32768 if ext else 0.],zero=[0.]*6,limits=limits.tolist())

def decode_frame(frame):
    if len(frame)!=14 or frame[0]!=0x83 or any(x>=128 for x in frame[1:]): raise ValueError('Bad encoder frame')
    return [frame[i]*128+frame[i+1] for i in range(2,14,2)],frame[1]

def angles(counts,p):
    m=np.asarray(p['limits'],int); return (np.asarray(counts,dtype=int)&m)*2*np.pi/(m+1)

def changed(p,names,x):
    out={k:list(v) for k,v in p.items()}
    for name,delta in zip(names,x):
        key,i,unit,_=PARAMS[name]; out[key][i]+=float(delta)*unit
    return out

def fk(q,p,ends=False):
    q=np.atleast_2d(q)+p['zero']; n=len(q); T=np.broadcast_to(np.eye(4),(n,4,4)).copy(); points=[T[:,:3,3].copy()]
    for i in range(6):
        c,s=np.cos(q[:,i]),np.sin(q[:,i]); ca,sa=np.cos(p['alpha'][i]),np.sin(p['alpha'][i]); a,d=p['A'][i],p['D'][i]
        cb,sb=np.cos(p['beta'][0]),np.sin(p['beta'][0])
        M=np.zeros((n,4,4)); M[:,3,3]=1
        if i==2:
            M[:,0,0]=c*cb; M[:,0,1]=-s*cb; M[:,0,2]=sb; M[:,0,3]=sb*d+a
            M[:,1,0]=s*ca+sa*sb*c; M[:,1,1]=c*ca-sa*sb*s; M[:,1,2]=-sa*cb; M[:,1,3]=-sa*cb*d
            M[:,2,0]=s*sa-ca*sb*c; M[:,2,1]=c*sa+s*sb*ca; M[:,2,2]=ca*cb; M[:,2,3]=cb*ca*d
        else:
            M[:,0,0]=c; M[:,0,1]=-s; M[:,0,3]=a
            M[:,1,0]=s*ca; M[:,1,1]=c*ca; M[:,1,2]=-sa; M[:,1,3]=-sa*d
            M[:,2,0]=s*sa; M[:,2,1]=c*sa; M[:,2,2]=ca; M[:,2,3]=ca*d
        T=T@M; points.append(T[:,:3,3].copy())
    return np.stack(points,axis=1) if ends else T[:,:3,3]

class SerialArm:
    def __init__(self,port,baud):
        import serial
        self.s=serial.Serial(port,int(baud),timeout=.15,write_timeout=1,bytesize=8,parity='N',stopbits=1)
        try:
            self.s.reset_input_buffer(); buf=b''; deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                self.s.write(b'IMMC'); buf=(buf+self.s.read(64))[-128:]
                if b'IMMC' in buf: break
            else: raise IOError('No IMMC echo. Check COM/baud; close MUS; power-cycle in home position.')
            self.s.reset_input_buffer(); self.s.write(b'BEGIN')
            if self.string()!='MSCR': raise IOError('Unexpected product ID')
            self.info={k:self.query_string(cmd) for k,cmd in [('product',0xc8),('model',0xca),('serial',0xcb),('comment',0xcc),('format',0xcd),('firmware',0xce)]}
            if self.info['format']!='Format DH0.5': raise ValueError('Unsupported parameter format: '+self.info['format'])
            if self.info['comment'] not in ('Standard','Standard+Beta'): raise ValueError('Unknown geometry variant')
            maxes=self.query(0xc6,24); block=self.block(0xc0); ext=self.block(0xd3) if 'Beta' in self.info['comment'] else b''
            self.p=factory(block,ext,maxes)
        except BaseException:
            self.close(); raise
    def read(self,n):
        b=b''; deadline=time.monotonic()+2
        while len(b)<n and time.monotonic()<deadline: b+=self.s.read(n-len(b))
        if len(b)!=n: raise IOError('Serial timeout')
        return b
    def string(self):
        b=b''
        for _ in range(128):
            c=self.read(1)
            if c==b'\0': return b.decode('ascii')
            b+=c
        raise IOError('String too long')
    def header(self,c):
        self.s.write(bytes([c])); h=self.read(1)
        if h!=bytes([c]): raise IOError(f'Expected {c:02X}, received {h.hex()}')
    def query(self,c,n): self.header(c); return self.read(n)
    def query_string(self,c): self.header(c); return self.string()
    def block(self,c):
        self.header(c); n=self.read(1)[0]; return self.read(n)
    def sample(self): return decode_frame(bytes([0x83])+self.query(0x83,13))
    def close(self):
        try: self.s.write(b'\xc5')
        except Exception: pass
        self.s.close()

def sample_factory():
    return factory(bytes.fromhex('00 00 40 0e ff f4 3f ca bf fa c0 14 00 00 03 c3 28 0f 02 0f fe 6d 01 8f 20 6c fc 8a ff f5 24 32 01 3f eb 6b'), bytes.fromhex('00 09'),bytes.fromhex('03 3f ff 00 00 00 00 00 00 00 00 00 3f ff 3f ff 1f ff 0f ff 0f ff 00 00'))

def fit_model(p,records,faces,names):
    """Records: kind seat/face, target, set fit/check, q (radians). Face geometry n,d is centred CAD."""
    train=[r for r in records if r['set']=='fit']; check=[r for r in records if r['set']=='check']; k=len(names)
    if not k or len(train)<max(12,3*k): raise ValueError('Select parameters and collect more fit samples (minimum 12 or 3 per parameter).')
    q=np.array([r['q'] for r in train],dtype=float); pos=fk(q,p)
    seats={t:np.array([i for i,r in enumerate(train) if r['kind']=='seat' and r['target']==t]) for t in sorted({r['target'] for r in train if r['kind']=='seat'})}
    fs={t:np.array([i for i,r in enumerate(train) if r['kind']=='face' and r['target']==t]) for t in sorted({r['target'] for r in train if r['kind']=='face'})}
    if any(len(ix)<3 for ix in seats.values()): raise ValueError('Each fit seat requires at least 3 distinct poses.')
    if not seats and not fs: raise ValueError('No fit targets')
    init=np.zeros(6); has=bool(fs)
    if has:
        N=[]; M=[]; C=[]; D=[]
        for t,ix in fs.items():
            if len(ix)<3: raise ValueError('Each fit face requires at least 3 non-collinear touches.')
            center=pos[ix].mean(0); _,s,v=np.linalg.svd(pos[ix]-center,full_matrices=False)
            if s[1]<1.: raise ValueError('Spread face touches across the face: '+t)
            N.append(faces[t]['normal']); M.append(v[-1]); C.append(center); D.append(faces[t]['offset'])
        N,M,C,D=map(np.array,(N,M,C,D))
        if np.linalg.matrix_rank(N,tol=.01)<3: raise ValueError('Use at least three independent cube face normals.')
        best=None
        for signs in itertools.product([-1,1],repeat=len(N)):
            H=N.T@(M*np.array(signs)[:,None]); u,_,vt=np.linalg.svd(H); R=vt.T@np.diag([1,1,np.linalg.det(vt.T@u.T)])@u.T
            W=N@R.T; t=np.linalg.lstsq(W,(W*C).sum(1)-D,rcond=None)[0]
            cost=sum(np.sum(((pos[ix]-t)@R@np.array(faces[f]['normal'])-faces[f]['offset'])**2) for f,ix in fs.items())
            if best is None or cost<best[0]: best=(cost,R,t)
        init=np.r_[Rotation.from_matrix(best[1]).as_rotvec(),best[2]]
    def residual(x,base=False):
        pp=p if base else changed(p,names,x[:k]); P=fk(q,pp); rr=[]
        for ix in seats.values(): rr.extend((P[ix]-P[ix].mean(0)).ravel())
        if has:
            R=Rotation.from_rotvec(x[k:k+3]).as_matrix(); t=x[k+3:k+6]; local=(P-t)@R
            for f,ix in fs.items(): rr.extend(local[ix]@np.array(faces[f]['normal'])-faces[f]['offset'])
        return np.array(rr)
    x0=np.r_[np.zeros(k),init] if has else np.zeros(k)
    lim=np.array([PARAMS[n][3] for n in names]); lo=np.r_[-lim,[-np.inf]*6] if has else -lim; hi=np.r_[lim,[np.inf]*6] if has else lim
    if has:
        baseline=least_squares(lambda z:residual(np.r_[np.zeros(k),z],True),init,max_nfev=200); x0[k:]=baseline.x
    b=residual(x0); opt=least_squares(residual,x0,bounds=(lo,hi),x_scale='jac',max_nfev=400,loss='linear'); J=opt.jac[:,:k]
    if has:
        nuisance=opt.jac[:,k:]; J=J-nuisance@np.linalg.pinv(nuisance)@J
    singular=np.linalg.svd(J,compute_uv=False); rank=int(sum(singular>max(1e-6,singular[0]*1e-5)))
    valid=bool(opt.success and rank==k and not np.any(opt.active_mask[:k]) and len(opt.fun)>k+(6 if has else 0))
    corrected=changed(p,names,opt.x[:k]); report={'fit_samples':len(train),'check_samples':len(check),'rank':rank,'parameters':k,'condition':float(singular[0]/singular[-1]) if singular[-1]>1e-12 else None,'candidate_identifiable':valid,'fit_component_rms_before_mm':float(np.sqrt(np.mean(b*b))),'fit_component_rms_after_mm':float(np.sqrt(np.mean(opt.fun**2))),'corrections':dict(zip(names,map(float,opt.x[:k]))),'validation':[]}
    def eval_rows(pp,x):
        P=fk(q,pp); rows=[]
        for r in check:
            v=fk([r['q']],pp)[0]; target=r['target']
            if r['kind']=='seat' and target in seats: e=float(np.linalg.norm(v-P[seats[target]].mean(0)))
            elif r['kind']=='face' and has and target in faces:
                R=Rotation.from_rotvec(x[k:k+3]).as_matrix(); e=float(abs((v-x[k+3:k+6])@R@np.array(faces[target]['normal'])-faces[target]['offset']))
            else: e=None
            rows.append(e)
        return rows
    pre=eval_rows(p,x0); post=eval_rows(corrected,opt.x)
    for r,a,b in zip(check,pre,post): report['validation'].append(dict(target=r['target'],kind=r['kind'],before_mm=a,after_mm=b))
    for label,values in [('before',pre),('after',post)]:
        v=[x for x in values if x is not None]; report['check_rms_'+label+'_mm']=float(np.sqrt(np.mean(np.square(v)))) if v else None
    # Isolated fitted parameter effects (not independently measured component errors).
    report['parameter_effects']={}
    for i,name in enumerate(names):
        key,j,unit,_=PARAMS[name]; delta=float(opt.x[i]); effect=fk(q,changed(p,[name],[delta]))-pos
        report['parameter_effects'][name]={'factory_value':float(p[key][j]/unit),'candidate_value':float(corrected[key][j]/unit),'estimated_change':delta,'isolated_tip_displacement_rms_mm':float(np.sqrt(np.mean(np.sum(effect**2,axis=1))))}
    report['encoder_step_sensitivity']={}
    for i,name in enumerate(NAMES):
        step=2*np.pi/(p['limits'][i]+1); qs=q.copy();qs[:,i]+=step; displacement=np.linalg.norm(fk(qs,p)-pos,axis=1)
        report['encoder_step_sensitivity'][name]={'step_deg':float(np.degrees(step)),'tip_motion_rms_mm_per_count':float(np.sqrt(np.mean(displacement**2))),'max_mm_per_count':float(max(displacement))}
    report['effect_note']='Isolated effects are modeled sensitivity, not additive or proof of physical damage. Encoder step sensitivity is not measured encoder error.'
    report['validation_note']='Seat errors are 3D distance to fit centroid; face errors are normal distance to fitted plane. Not a traceable accuracy certificate.'
    return corrected,report
