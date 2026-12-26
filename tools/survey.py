"""Render the whole original coarsely; save thumbnails and code coverage."""
import sys,time,pickle
from emu import *; from PIL import Image
step=int(sys.argv[1]) if len(sys.argv)>1 else 1000
res=sys.argv[2] if len(sys.argv)>2 else '0'
out=ROOT+'/re/ref'; os.makedirs(out,exist_ok=True)
t=[0]; cov={}; t0=time.time()
def fr(e,p):
    im=e.image(p); Image.fromarray(im).save(f'{out}/s{e.w}_{t[0]:07d}.png')
    print(e.nframe,t[0],'%.1fs'%(time.time()-t0),im.mean().round(1),flush=True); t[0]+=step
e=Emu('n'+res,fr,lambda:t[0])
e.u.hook_add(UC_HOOK_EDGE_GENERATED,lambda u,cur,prev,_:cov.__setitem__(cur.pc,max(cur.size,cov.get(cur.pc,0))),begin=0x401000,end=0x40ffff)
try: e.run()
finally:
    pickle.dump(cov,open(out+'/cov.pkl','wb')); print(e.stopped,e.nframe,len(cov),[(hex(a),n,hex(c)) for a,n,c in e.allocs])
