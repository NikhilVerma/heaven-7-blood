"""Compare the loaded scene: original memory (emulated) against the Blood port's dump."""
import sys,subprocess,numpy as np,pickle
from emu import *
W,H=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (320,176)
res={320:'0',512:'1',640:'2',800:'3'}[W]
out=ROOT+'/re/dump'; os.makedirs(out,exist_ok=True)
r=subprocess.run([ROOT+'/build/h7','load',out,str(W),str(H),ROOT+'/blood/data/h7.bin'],capture_output=True,text=True)
print(r.stderr[-1500:],r.returncode)
if r.returncode: sys.exit(1)
e=Emu('n'+res); 
def stop(e): e.stopped='loaded'; e.u.emu_stop()
e.at(0x40b84d,stop); e.run()
b=e.d(0x42a3f8); O=b+0x1e0; n=(e.d(b+0x44)-O)//0x200
mem=np.frombuffer(e.rd(O,n*0x200),'<u4').reshape(n,128)
mine=np.fromfile(out+'/words.bin','<u4').reshape(-1,128)
L=np.fromfile(out+'/links.bin','<u4').reshape(-1,8)
print('objects orig',n,'port',len(L),'tracks',(e.d(b+0x38)-b-0x2801e0)//0xa8,'keys',(e.d(b+0x34)-b-0x2401e0)//0x40)
def oi(p): return 0xffffffff if p==0 else (p-O)//0x200
bad={}; nb=0
for i in range(min(n,len(L))):
    m=mem[i]
    for name,a,c in (('active',m[0]&255,L[i,1]),('flags',(m[0]>>8)&255,L[i,2]),('next',oi(int(m[1])),L[i,3]),('child',oi(int(m[2])),L[i,4]),('parent',oi(int(m[3])),L[i,5]),('run',m[4],L[i,6])):
        if a!=c: bad.setdefault((name,int(L[i,0])),[]).append((i,hex(a),hex(c)))
    for w in range(6,128):
        a,c=int(m[w]),int(mine[i,w])
        if a==c: continue
        if O<=a<O+n*0x200 and (a-O)//0x200==c: continue
        if w in(9,10) and a>=HEAP and c: continue
        if w==0xbc//4 and a>=HEAP: continue
        bad.setdefault((hex(w*4),hex(L[i,0])),[]).append((i,hex(a),hex(c)))
for k,v in sorted(bad.items(),key=str): print(k,len(v),v[:4])
# images
d=open(out+'/images.bin','rb').read(); p=0; ok=0
while p<len(d):
    i,a,c=np.frombuffer(d[p:p+12],'<u4'); p+=12
    A=np.frombuffer(d[p:p+4*a],'<u4'); p+=4*int(a); C=np.frombuffer(d[p:p+c],'u1'); p+=int(c); i=int(i)
    m=mem[i]; w,h,st=int(m[6]),int(m[7]),int(m[8])
    if i==1 or L[i,0] in(3,0x11): continue
    if m[9]:
        o=np.frombuffer(e.rd(int(m[9]),h*st),'<u4').reshape(h,-1); q=A[:o.size].reshape(o.shape)
        if (o!=q).any(): print('px32 differs obj',i,hex(L[i,0]),(w,h),'count',(o!=q).sum(),'first',np.argwhere(o!=q)[:3].tolist(),[hex(x) for x in o[o!=q][:4]],[hex(x) for x in q[o!=q][:4]])
        else: ok+=1
    if m[10]:
        hh=h*int(m[11]) if L[i,0]==0x31 else h
        base=int(m[13]) if L[i,0]==0x31 else int(m[10])
        if L[i,0]==0x31: hh=0xc0*int(m[11])
        o=np.frombuffer(e.rd(base,hh*st//4),'u1').reshape(hh,-1); q=C[:o.size]
        if q.size<o.size: print('px8 size',i,o.shape,q.size); continue
        q=q.reshape(o.shape)
        if (o!=q).any(): print('px8 differs obj',i,hex(L[i,0]),(w,h),'count',(o!=q).sum(),'first',np.argwhere(o!=q)[:3].tolist(),o[o!=q][:6],q[o!=q][:6])
        else: ok+=1
print('images equal',ok)
# Keys: compare the time, the values the track really uses, and the easing.
nk=(e.d(b+0x34)-b-0x2401e0)//0x40; nt=(e.d(b+0x38)-b-0x2801e0)//0xa8
K=np.frombuffer(e.rd(b+0x2401e0,nk*0x40),'<u4').reshape(-1,16); M=np.fromfile(out+'/keys.bin','<u4').reshape(-1,16)
starts=[(e.d(b+0x2801e0+t*0xa8+0x20)-b-0x2401e0)//0x40 for t in range(nt)]+[nk]
diff=0; quiet=0
for t in range(nt):
    nf=e.d(b+0x2801e0+t*0xa8); a,z=starts[t],starts[t+1]
    use=[0]+list(range(1,1+nf))+[8,9,10,11,12]
    first=1 if nf else 0
    x=(K[a:z][:,use]!=M[a:z][:,use]).any(1)
    if x.any():
        diff+=int(x.sum())
        if quiet<8: r=int(np.argmax(x)); print('track',t,'values',nf,'key',r,'of',z-a,[hex(v) for v in K[a+r][use]],[hex(v) for v in M[a+r][use]]); quiet+=1
print('tracks',nt,'keys',nk,'keys differing in used values',diff)
