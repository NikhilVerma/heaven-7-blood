"""Compare the traced grid corners of every 3D scene. Usage: cmp_verts.py [step_ms] [scene]
With a scene number it compares every pixel of that scene."""
import sys,subprocess,numpy as np
from emu import *
step=int(sys.argv[1]) if len(sys.argv)>1 else 6000
ONE=int(sys.argv[2]) if len(sys.argv)>2 else None; G=8 if ONE is None else 1; cnt=[0]
out=ROOT+'/re/dump'; now=[0]; times=[]; got=[]; info=[]; st={'on':False,'pend':None}
def frame(e,p): now[0]+=step
e=Emu('n0',frame,lambda:now[0]); e.at(0x40b84d,lambda e:st.__setitem__('on',True))
e.at(0x409a50,lambda e:times.append(e.r('ebx')) if st['on'] else None)
def view(e):
    if st['on'] and st['pend'] is None: st['pend']=1; e.u.emu_stop()
e.at(0x401e46,view)
END=STUB+0xfff0; V=STK+0x3000; R=STK+0x4000
start=0x40168c; e.wr('esp',STK+0xff000); e.wd(STK+0xff000,END)
while True:
    e.u.emu_start(start,0)
    if st['pend'] is None: break
    ctx=e.u.context_save(); E=e.r('ebp'); W,H=e.d(E+0x98),e.d(E+0x9c); tab=e.d(E+0xbc); sp=e.r('esp'); fid=e.d(E+0x128)
    e.wd(E+0x5c,0); row=[]
    k=cnt[0]; cnt[0]+=1
    for y in range(0,H+1,G) if ONE in(None,k) else ():
        for x in range(0,W+1,G):
            e.u.mem_write(R,e.rd(tab+(y*(W+1)+x)*16,16)); e.u.mem_write(V,bytes(0x100))
            e.wr('esp',sp-0x400); e.wd(sp-0x400,END); e.wr('ebp',E); e.wr('esi',V); e.wr('edi',R)
            e.u.emu_start(0x4019f0,END); row.append(e.rd(R+8,4)+e.rd(V,0x80))
    if row: got.append(np.frombuffer(b''.join(row),'<u4').reshape(-1,33))
    if row: info.append((len(times)-1,W,H,fid))
    e.u.context_restore(ctx); start=0x401e46
    # Step over the hooked instruction, then carry on.
    st['pend']=1; e.u.emu_start(start,0,count=1); start=e.r('eip'); st['pend']=None
np.array(times,'<u4').tofile(out+'/times.bin')
r=subprocess.run([ROOT+'/build/h7','verts',out,'320','176',ROOT+'/blood/data/h7.bin']+([str(ONE)] if ONE is not None else []),capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr)
M=np.fromfile(out+'/verts.bin','<u4').reshape(-1,33); A=np.concatenate(got); print('scenes',len(got),'corners',len(A),len(M))
if len(A)!=len(M): sys.exit('corner counts differ')
A=A.copy(); M=M.copy(); names=['mask']+[f'{l}.{n}' for l in range(4) for n in('flags','tex','add0','add1','u','v','light0','light1')]
live=np.ones(len(A),bool); use=np.zeros(A.shape,bool); use[:,0]=True
for l in range(4):
    b=1+l*8; A[:,b]&=0xfffff; M[:,b]&=0xfffff; use[live,b:b+8]=True; use[:,b+1]=False
    live&=(A[:,b]&0xc)!=0
bad=(A!=M)&use; print('corners that match exactly',int((~bad.any(1)).sum()),'of',len(A))
p=0
for k,(f,W,H,_) in enumerate(info):
    n=len(got[k]); b=bad[p:p+n]
    if b.any():
        j=int(np.argmax(b.any(1))); c=np.nonzero(b[j])[0]
        print('scene',k,'frame',f,'bad',int(b.any(1).sum()),'of',n,{names[q]:int(b[:,q].sum()) for q in np.nonzero(b.any(0))[0]})
        print('    corner',(j%(W//G+1)*G,j//(W//G+1)*G),[(names[q],hex(A[p+j,q]),hex(M[p+j,q])) for q in c[:5]])
    p+=n

if ONE is not None:
    j=np.nonzero(bad[:,1:].any(1))[0]
    for q in j[:: max(1,len(j)//12)]:
        c=np.nonzero(bad[q])[0]; print('   ',(int(q%(W+1)),int(q//(W+1))),'layers',[hex(A[q,1+8*l]) for l in range(4) if use[q,1+8*l]],[(names[x],hex(A[q,x]),hex(M[q,x])) for x in c[:4]])
