"""Compare the mixed music, sample by sample. Usage: cmp_music.py [seconds]"""
import sys,subprocess,numpy as np
from emu import *
sec=int(sys.argv[1]) if len(sys.argv)>1 else 170; out=ROOT+'/re/dump'
e=Emu('n0'); st={}
e.at(0x40bee1,lambda e:(setattr(e,'stopped','music'),e.u.emu_stop())); e.run()
P=e.d(0x42a400); SP=STK+0xe0000; END=STUB+0xfff0; BUF=e.alloc(0x8000)
def call(fn,**r):
    e.wr('esp',SP); e.wd(SP,END)
    for k,v in r.items(): e.wr(k,v)
    e.u.emu_start(fn,END)
e=e; e.u.mem_write(P+0x67,b'\1')
u=e.u
# The stop hook sits on the first instruction of the start routine, so step past it.
e.wr('esp',SP); e.wd(SP,END); e.wr('eax',0); st['go']=1
u2=[]
e.at(0x40bee2,lambda e:None)
e.wr('esp',SP-4); e.wd(SP-4,e.r('ebp')); u.emu_start(0x40bee2,END)
e.wd(P+0x80,0); e.wd(P+0x84,44100); call(0x40e338,ebp=P)
A=[]
for i in range(sec*44100//4096):
    call(0x40e50b,ebp=P,ebx=4096*4,edi=BUF); A.append(e.rd(BUF,4096*4))
A=np.frombuffer(b''.join(A),'<i2').reshape(-1,2)
A.astype('<i2').tofile(out+'/music_ref.raw')
print('state: tick',e.d(P)&0xff,'done',e.d(P+0x90),'scale',hex(e.d(P+0x88)),'step',hex(e.d(P+0x2c)),'next',hex(e.d(P+0x30)),'order',e.d(P+0x14),'row',e.d(P+8),'jump',hex(e.d(P+0x18)),'speed',hex(e.d(P)),'channels',e.d(P+0x1c0))
r=subprocess.run([ROOT+'/build/h7','music',out,str(sec),'0',ROOT+'/blood/data/h7.bin'],capture_output=True,text=True)
if r.returncode: sys.exit(r.stderr[-1500:])
M=np.fromfile(out+'/music.raw','<i2').reshape(-1,2); d=np.abs(A.astype(int)-M).max(1)
print('samples',len(A),len(M),f'equal {100*(d==0).mean():.4f}%','largest step',d.max(),'peak',int(np.abs(A.astype(int)).max()))
if d.any():
    i=int(np.argmax(d>0)); print('first difference at sample',i,f'({i/44100:.3f} s)',A[i:i+4].tolist(),M[i:i+4].tolist())
