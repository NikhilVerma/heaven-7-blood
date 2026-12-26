"""Compare every pixel of every 3D scene, before glow sprites and 2D layers. Usage: cmp_solo.py [step_ms] [W H] [scene]
With a scene number it also compares every inner ray of that scene."""
import sys,subprocess,numpy as np
from emu import *
from PIL import Image
step=int(sys.argv[1]) if len(sys.argv)>1 else 6000
W0,H0=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (320,176)
ONE=int(sys.argv[4]) if len(sys.argv)>4 else None; rays=[]; cur=[None]
out=ROOT+'/re/dump'; now=[0]; times=[]; A=[]; B=[]; info=[]; st={'on':False,'open':False}
def frame(e,p): now[0]+=step
e=Emu('n'+{320:'0',512:'1',640:'2',800:'3'}[W0],frame,lambda:now[0]); e.at(0x40b84d,lambda e:st.__setitem__('on',True))
e.at(0x409a50,lambda e:times.append(e.r('ebx')) if st['on'] else None)
def pic(e):
    E=e.r('ebp'); w,h,s=e.d(E+0x98),e.d(E+0x9c),e.d(E+0xa0); return w,h,np.frombuffer(e.rd(e.d(E+0xa4),s*h),'<u4').reshape(h,s//4)[:,:w].copy()
def begin(e):
    if st['on']: w,h,p=pic(e); B.append(p); info.append((len(times)-1,w,h)); st['open']=True
def end(e):
    if st['open']: A.append(pic(e)[2]); st['open']=False
def enter(e):
    if len(info)-1==ONE and st['open']: cur[0]=(e.r('esi')-(e.d(e.r('ebp')+0x5c)<<5),struct.unpack('<HH',e.rd(e.r('edi'),4)),e.d(e.r('ebp')+0x68))
def leave(e):
    if cur[0]: v,xy,m=cur[0]; rays.append((xy,m,np.frombuffer(e.rd(v,0x80),'<u4').reshape(4,8)[:,[0,2,3,4,5,6,7]].copy())); cur[0]=None
if ONE is not None: e.at(0x401907,enter); e.at(0x4019ef,leave)
e.at(0x401e46,begin); e.at(0x401f52,end); e.run()
np.array(times,'<u4').tofile(out+'/times.bin'); np.concatenate([b.ravel() for b in B]).tofile(out+'/before.bin')
r=subprocess.run([ROOT+'/build/h7','solo',out,str(W0),str(H0),ROOT+'/blood/data/h7.bin']+([str(ONE)] if ONE is not None else []),capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr[-1500:])
print(r.stderr.strip()); M=np.fromfile(out+'/after.bin','<u4'); p=0; same=tot=0; rows=[]
for k,(f,w,h) in enumerate(info):
    m=M[p:p+w*h].reshape(h,w); p+=w*h; a=A[k]
    ca=np.stack([(a>>s)&255 for s in(16,8,0)],-1).astype(int); cm=np.stack([(m>>s)&255 for s in(16,8,0)],-1).astype(int)
    d=np.abs(ca-cm).max(-1); same+=int((d==0).sum()); tot+=d.size
    if (d>0).any(): rows.append((int((d>0).sum()),k,f,int(d.max()),np.argwhere(d>0)[0][::-1].tolist())); 
    if (d>0).sum()==max([r[0] for r in rows] or [0]) and (d>0).any(): Image.fromarray(np.concatenate([ca,cm,np.minimum(d*4,255)[...,None].repeat(3,-1)],0).astype('u1')).save(out+'/worst.png')
print('pixels equal',same,'of',tot,f'({100*same/tot:.4f}%), scenes fully equal',len(info)-len(rows),'of',len(info))
for r in sorted(rows,reverse=True)[:12]: print('  pixels off',r[0],'scene',r[1],'frame',r[2],'largest step',r[3],'first at',r[4])

if ONE is not None:
    L=np.fromfile(out+'/log.bin','<u4').reshape(-1,31); L=L[L[:,2]!=0]; port=[((int(l[0]),int(l[1])),int(l[2]),l[3:].reshape(4,7)) for l in L]
    print('inner rays original',len(rays),'port',len(port)); shown=0
    for n,(a,b) in enumerate(zip(rays,port)):
        k=1
        while k<4 and a[2][k-1,0]&0xc: k+=1
        x=a[2][:k].copy(); y=b[2][:k].copy(); x[:,0]&=0xfffff
        if a[0]!=b[0] or a[1]!=b[1] or (x!=y).any():
            print('ray',n,'original',a[0],hex(a[1]),'port',b[0],hex(b[1])); shown+=1
            if a[0]==b[0]:
                for l in range(k):
                    if (x[l]!=y[l]).any(): print('    layer',l,[hex(v) for v in x[l]],[hex(v) for v in y[l]])
            if a[0]!=b[0] or shown>5: break
