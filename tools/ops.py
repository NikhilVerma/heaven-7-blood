"""Trace the scene script as the original executes it."""
from emu import *; import collections
e=Emu('n0'); log=[]; first=[0]
def op(e): log.append((e.r("edi"),e.rd(e.r("edi"),1)[0],(e.r("esi")-e.d(0x42a3f8)-0x1e0)//0x200)) if e.rd(e.r("edi"),1)[0] else None
e.at(0x409a20,op)
e.on_frame=lambda e,p:(first.__setitem__(0,first[0]+1), first[0]>1 and (setattr(e,'stopped','x'), e.u.emu_stop()))
try: e.run()
except Exception as x: print(x)
print(len(log)); c=collections.Counter(o for _,o,_ in log); print(sorted((hex(k),v) for k,v in c.items()))
types=collections.Counter(e.rd(a+1,1)[0] for a,o,_ in log if o==1); print('types',sorted((hex(k),v) for k,v in types.items()))
print('script %x..%x'%(log[0][0],log[-1][0]))
s=''
for i,(a,o,n) in enumerate(log[:-1]): s+= f'{a:x} op{o:x} cur{n} {e.rd(a+1,min(24,log[i+1][0]-a-1)).hex()}\n'
open(ROOT+'/re/out/script.txt','w').write(s)
b=e.d(0x42a3f8); print('objects used',(e.d(b+0x44)-b-0x1e0)//0x200,'keys',(e.d(b+0x34)-b-0x2401e0)//0x40,'tracks',(e.d(b+0x38)-b-0x2801e0)//0xa8)
print('pool c01e0->', hex(b))
