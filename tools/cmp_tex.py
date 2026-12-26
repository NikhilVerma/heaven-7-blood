"""Compare every step of one texture recipe. Usage: cmp_tex.py OBJECT"""
import sys,subprocess,numpy as np
from emu import *
obj=int(sys.argv[1]); out=ROOT+'/re/dump'
r=subprocess.run([ROOT+'/build/h7','load',out,'320','176',ROOT+'/blood/data/h7.bin',str(obj)],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr)
P=np.fromfile(out+'/steps.bin','<u4').reshape(-1,5,65536)
e=Emu('n0'); st={'on':False,'n':0}
def begin(e):
    o=(e.r('esi')-e.d(0x42a3f8)-0x1e0)//0x200 if 0 else None
def step(e):
    b=e.d(0x42a3f8); cur=(e.d(b+0x44)-b-0x1e0)//0x200-1
    if cur!=obj: return
    a=np.frombuffer(e.rd(e.d(0x42a210),5*0x40000),'<u4').reshape(5,-1); m=P[st['n']]; st['n']+=1
    op=e.rd(e.r('esi'),14).hex(' ')
    print(st['n'],'before',op,[int(((a[i]^m[i])&0xffffff!=0).sum()) for i in range(5)])
    for i in range(5):
        k=np.nonzero((a[i]^m[i])&0xffffff)[0]
        if len(k): print('   buf',i,[(int(x&255),int(x>>8),hex(a[i][x]),hex(m[i][x])) for x in k[:4]]); e.stopped='diff'; e.u.emu_stop()
e.at(0x40d455,step); e.at(0x40b84d,lambda e:(setattr(e,'stopped','end'),e.u.emu_stop())); e.run()
