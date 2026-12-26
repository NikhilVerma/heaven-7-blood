"""How close the 4K picture stays to the original's look, over the whole demo.
Averages both down to 160x88, so only colour, light and layout count. Usage: cmp_sharp.py [STEP_SECONDS]"""
import sys,numpy as np
from look import run,rgb,out
step=float(sys.argv[1]) if len(sys.argv)>1 else 2
T=[i*step for i in range(int(168/step))]; res=[]
def small(a):
    h,w=a.shape; k=w//160
    return np.stack([((a>>s)&255).reshape(88,k,160,k).mean((1,3)) for s in (16,8,0)],-1)
for i in range(0,len(T),12):
    t=T[i:i+12]; A=run('frames',640,352,t); B=run('sharp',3840,2112,t)
    for j,s in enumerate(t): res.append((np.abs(small(A[j])-small(B[j])).mean(),s))
v=np.array([r[0] for r in res]); print(f'frames {len(v)}  mean difference {v.mean():.2f} of 255  worst {v.max():.2f}')
for d,s in sorted(res)[::-1][:12]: print(f'  {s:6.1f} s  {d:.2f}')
