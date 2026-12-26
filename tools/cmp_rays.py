"""Fire the same rays at each solid in the original code and in the port. Hit distances must match exactly."""
import sys,subprocess,numpy as np
from emu import *
PER=int(sys.argv[1]) if len(sys.argv)>1 else 40
out=ROOT+'/re/dump'; now=[0]; st={'on':False}; objs={}
SOLID={0x14,0x18,0x19,0x21,0x2b,0x1a,0x1c,0x2c,0x22,0x25,0x3a,0x36}
kind=np.fromfile(out+'/links.bin','<u4').reshape(-1,8)[:,0]
def frame(e,p):
    if st['on']:
        b=e.d(0x42a3f8); O=st['O']=b+0x1e0; n=(e.d(b+0x44)-O)//0x200
        a=np.frombuffer(e.rd(O,n*0x200),'<u4').reshape(n,128)
        for i in range(n):
            # Only solids that have been placed.
            if int(kind[i]) in SOLID and a[i,0]&255 and a[i,0x130//4:0x154//4].any(): objs.setdefault(i,[]).append(a[i].copy())
    now[0]+=6000
e=Emu('n0',frame,lambda:now[0]); e.at(0x40b84d,lambda e:st.__setitem__('on',True)); e.run()
rng=np.random.default_rng(7); O=st['O']; RAY=STK+0x1000; PREP=STK+0x2000; END=STUB+0xfff0
def call(fn,o,ray,ebx):
    e.wr('esp',STK+0xf0000); e.wd(STK+0xf0000,END); e.wr('esi',o); e.wr('edi',ray); e.wr('ebx',ebx); e.wr('ebp',O-0x1e0)
    e.u.emu_start(fn,END); return e.r('eflags')&1
rec=[]; want=[]; who=[]
for i,states in objs.items():
    for words in states[:: max(1,len(states)//3)]:
        e.u.mem_write(O+i*0x200,words.tobytes()); pos=words[0x40//4:0x4c//4].view('f4')
        size=float(words[0x164//4:0x165//4+1].view('f4')[0]); size=size if 1<abs(size)<1e6 else 3000.
        for _ in range(PER):
            o=(pos+rng.normal(size=3)*abs(size)*rng.choice([.5,2,5])).astype('f4')
            tgt=pos+rng.normal(size=3)*abs(size)*.6; d=tgt-o; d=(d/np.linalg.norm(d)).astype('f4')
            rec.append(np.concatenate([[i],words,o.view('u4'),d.view('u4')]).astype('<u4'))
            row=[]
            for prim in(1,0):
                e.u.mem_write(RAY,o.tobytes()+d.tobytes()+struct.pack('<II',0x4e800000,0)+bytes(0x180))
                oa=O+i*0x200
                if prim: call(e.d(oa+0xa0),oa,RAY,PREP); c=call(e.d(oa+0xa8),oa,RAY,PREP)
                elif kind[i]==0x1c: row+=[0,0x4e800000,0,0,0]; continue   # the original has no such test for this shape
                else: c=call(e.d(oa+0xa4),oa,RAY,PREP)
                f=np.frombuffer(e.rd(RAY+0x5c-0x18,0x18),'<u4'); hit=e.d(RAY+0x1c)!=0
                row+=[int(hit),e.d(RAY+0x18),int(f[0]!=0),int(f[1]),int(f[2])]
            want.append(row); who.append(int(kind[i]))
np.concatenate(rec).tofile(out+'/rays.bin')
r=subprocess.run([ROOT+'/build/h7','rays',out,'320','176',ROOT+'/blood/data/h7.bin'],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr)
G=np.fromfile(out+'/hits.bin','<u4').reshape(-1,10); W=np.array(want,'<u4'); who=np.array(who)
for k in sorted(set(who)):
    s=who==k; a,b=W[s],G[s]
    for name,c in(('camera',slice(0,5)),('other',slice(5,10))):
        bad=(a[:,c]!=b[:,c]).any(1); hits=int((a[:,c][:,0]|a[:,c][:,2]).sum())
        print(hex(k),name,'rays',len(a),'hits',hits,'different',int(bad.sum()))
        for j in np.nonzero(bad)[0][:2]: print('    original',[hex(x) for x in a[j,c]],'port',[hex(x) for x in b[j,c]])
