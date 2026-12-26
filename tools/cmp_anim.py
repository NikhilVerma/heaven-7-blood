"""Compare animated object state over the whole demo. Usage: cmp_anim.py [step_ms]"""
import sys,subprocess,numpy as np
from emu import *
step=int(sys.argv[1]) if len(sys.argv)>1 else 1000
out=ROOT+'/re/dump'; os.makedirs(out,exist_ok=True)
now=[0]; times=[]; snaps=[]; st={'loaded':False}
def frame(e,p):
    if st['loaded']:
        b=e.d(0x42a3f8); O=b+0x1e0; n=(e.d(b+0x44)-O)//0x200
        snaps.append(np.frombuffer(e.rd(O,n*0x200),'<u4').reshape(n,128)); st['O']=O; st['n']=n
    now[0]+=step
e=Emu('n0',frame,lambda:now[0])
e.at(0x40b84d,lambda e:st.__setitem__('loaded',True))
# Every frame enters here with its time in ebx.
e.at(0x409a50,lambda e:times.append(e.r('ebx')) if st['loaded'] else None)
e.run()
times=times[:len(snaps)]
np.array(times,'<u4').tofile(out+'/times.bin')
r=subprocess.run([ROOT+'/build/h7','anim',out,'320','176',ROOT+'/blood/data/h7.bin'],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr)
n,O=st['n'],st['O']; M=np.fromfile(out+'/anim.bin','<u4').reshape(-1,n,128)
S=np.array(snaps); print('frames',S.shape[0],M.shape[0],'times',times[:3],times[-1])
S=S.copy(); S[:,:,0]&=255
kind=np.fromfile(out+'/links.bin','<u4').reshape(-1,8)[:,0]
ptr=(S>=O)&(S<O+n*0x200)
bad=(S!=M)&~(ptr&((S-O)//0x200==M))
bad[:,:,1:6]=False
# Addresses of pixels, points and lists, plus fields only the renderer fills in.
skip={0x2:[0x24,0x28],0x5:range(0x3c,0x4c,4),0xc:[*range(0x3c,0x4c,4),*range(0x64,0x78,4)],0xf:[*range(0x3c,0x4c,4),*range(0x64,0x78,4)],
      0x11:range(0x24,0x60,4),0x16:[0xc4,0xc8,0xcc],0x17:range(0xac,0xd0,4),0x29:[0xbc],0x31:[0x28,0x34],0x34:[0xa4,0xbc],0x35:[0xbc]}
for k,v in skip.items():
    for x in v: bad[:,kind==k,x//4]=False
solid=[k in(0x14,0x18,0x19,0x1a,0x1c,0x20,0x21,0x22,0x25,0x2b,0x2c,0x2d,0x36,0x3a) for k in kind]
for x in(0x120,0x128,0x12c,0x160): bad[:,solid,x//4]=False
for k in sorted(set(kind)):
    sel=bad[:,kind==k]; cols=np.nonzero(sel.any((0,1)))[0]
    if len(cols)==0: continue
    print('type',hex(k),'objects',int((kind==k).sum()))
    for c in cols:
        w=np.argwhere(sel[:,:,c]); f,i=w[0]; o=np.nonzero(kind==k)[0][i]
        a,b=S[f,o,c],M[f,o,c]
        print('   ',hex(c*4),'count',len(w),'first frame',f,'obj',o,hex(a),hex(b),np.uint32(a).view('f4'),np.uint32(b).view('f4'))
print('objects fully equal in all frames',int((~bad.any((0,2))).sum()),'of',n)
