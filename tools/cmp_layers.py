"""Compare both planes of the picture after every layer of one frame. Usage: cmp_layers.py step_ms frame"""
import sys,subprocess,numpy as np
from emu import *
step,F=int(sys.argv[1]),int(sys.argv[2]); W,H=320,176
out=ROOT+'/re/dump'; now=[0]; times=[]; L=[]; st={'on':False,'last':{}}; nf=[0]
def frame(e,p):
    if st['on']: nf[0]+=1
    now[0]+=step
    if nf[0]>F: e.stopped='done'; e.u.emu_stop()
def snap(e):
    # Runs before each layer, and once more at the end of the list.
    if not st['on'] or nf[0]!=F: return
    c,s=e.r('edi'),e.r('esi'); O=e.d(0x42a3f8)+0x1e0; prev=st['last'].get(c)
    if prev:
        n=e.d(c+0x20)*e.d(c+0x1c)
        L.append(((prev-O)//0x200,(c-O)//0x200,np.frombuffer(e.rd(e.d(c+0x24),n),'<u4').copy(),np.frombuffer(e.rd(e.d(c+0x28),n//4),'u1').copy()))
    st['last'][c]=s
e=Emu('n0',frame,lambda:now[0]); e.at(0x40b84d,lambda e:st.__setitem__('on',True))
e.at(0x409a50,lambda e:times.append(e.r('ebx')) if st['on'] else None); e.at(0x40b243,snap); e.run()
np.array(times[:F+1],'<u4').tofile(out+'/times.bin')
r=subprocess.run([ROOT+'/build/h7','frames',out,str(W),str(H),ROOT+'/blood/data/h7.bin',str(F)],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr[-1500:])
P=np.fromfile(out+'/layers.bin','<u4'); K=np.fromfile(out+'/links.bin','<u4').reshape(-1,8)[:,0]; p=0
print('layers original',len(L),'(showing only layers that change the counts)'); seen=None
for l,c,a,b in L:
    if p>=len(P): print('port has fewer layers'); break
    n=len(a); pl,pc=int(P[p]),int(P[p+1]); x=P[p+2:p+2+n]; y=P[p+2+n:p+2+2*n]; p+=2+2*n; row=n//H if n%H==0 else W
    da=((a^x)&0xffffff)!=0; db=b!=y
    msg=f'layer {l} type {int(K[l]):#x} on {c}: colour off {int(da.sum())}, light off {int(db.sum())}'
    if (pl,pc)!=(l,c): msg+=f'   port drew layer {pl} on {pc}'
    if da.any(): i=int(np.argmax(da)); msg+=f'  first colour {(i%row,i//row)} {int(a[i]):#x} {int(x[i]):#x}'
    if db.any(): i=int(np.argmax(db)); msg+=f'  first light {(i%row,i//row)} {int(b[i]):#x} {int(y[i]):#x}'
    now2=(int(da.sum()),int(db.sum()))
    if now2!=seen: print(msg)
    seen=now2
