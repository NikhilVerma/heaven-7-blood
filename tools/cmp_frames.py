"""Compare finished frames, pixel for pixel. Usage: cmp_frames.py [step_ms] [W H]"""
import sys,subprocess,numpy as np
from emu import *
from PIL import Image
step=int(sys.argv[1]) if len(sys.argv)>1 else 2000
W,H=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (320,176)
out=ROOT+'/re/dump'; now=[0]; times=[]; A=[]; st={'on':False}
def frame(e,p):
    if st['on']: A.append(e.image(p).copy())
    now[0]+=step
e=Emu('n'+{320:'0',512:'1',640:'2',800:'3'}[W],frame,lambda:now[0]); e.at(0x40b84d,lambda e:st.__setitem__('on',True))
e.at(0x409a50,lambda e:times.append(e.r('ebx')) if st['on'] else None); e.run()
times=times[:len(A)]; np.array(times,'<u4').tofile(out+'/times.bin')
r=subprocess.run([ROOT+'/build/h7','frames',out,str(W),str(H),ROOT+'/blood/data/h7.bin'],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr[-1500:])
print(r.stderr.strip())
Z=np.fromfile(out+'/zoom.bin','<i4').reshape(-1,4)
if len(Z):
    z=np.frombuffer(e.rd(e.d(0x42a3f0),W*H*8),'<i2').reshape(-1,4); q=np.argwhere((z!=Z).any(1)).ravel(); q=q[q>0]
    print('zoom weights that differ',len(q),'of',len(z),[(int(i%W),int(i//W),z[i].tolist(),Z[i].tolist()) for i in q[:4]])
M=np.fromfile(out+'/frames.bin','<u4').reshape(len(A),H,-1)[:,:,:W]
C=np.stack([(M>>s)&255 for s in(16,8,0)],-1).astype(int); A=np.array(A).astype(int); D=np.abs(A-C).max(-1)
n=(D>0).sum((1,2)); print(f'pixels equal {100*(D==0).mean():.4f}%  frames fully equal {(n==0).sum()} of {len(n)}  frames within 8 steps {(D.max((1,2))<=8).sum()}')
bad=[i for i in np.argsort(-n) if n[i]]
for i in bad[:16]: print('  frame',i,'ms',i*step,'pixels off',n[i],'largest step',D[i].max(),'mean',round(float(D[i].mean()),2))
if bad:
    pick=sorted(bad[:6]); Image.fromarray(np.concatenate([np.concatenate([A[i],C[i],np.minimum(D[i]*8,255)[...,None].repeat(3,-1)],1) for i in pick],0).astype('u1')).save(out+'/frames.png'); print('  picture shows frames',pick)
