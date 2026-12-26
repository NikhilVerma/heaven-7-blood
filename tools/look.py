"""Side by side: the original's look at 640x352 (left) and a 3840x2112 frame (right).
Usage: look.py OUT.png COMMAND SECONDS...   COMMAND is frames (unchanged effects) or sharp (4K effects)."""
import sys,subprocess,numpy as np
from PIL import Image
from emu import ROOT
out=ROOT+'/re/dump/look'; D=ROOT+'/blood/data/h7.bin'
def run(cmd,w,h,t):
    np.array([int(s*2048) for s in t],'<u4').tofile(out+'/times.bin')
    r=subprocess.run([ROOT+'/build/h7',cmd,out,str(w),str(h),D],capture_output=True,text=True)
    if r.returncode: sys.exit(r.stderr[-1500:])
    print(r.stderr.strip())
    return np.fromfile(out+'/frames.bin','<u4').reshape(len(t),h,w)
def rgb(a): return Image.fromarray(np.stack([(a>>16)&255,(a>>8)&255,a&255],-1).astype('u1'))
if __name__=='__main__':
    t=[float(x) for x in sys.argv[3:]]; a=run('frames',640,352,t); b=run(sys.argv[2],3840,2112,t)
    sheet=Image.new('RGB',(1290,356*len(t)))
    for i in range(len(t)):
        sheet.paste(rgb(a[i]),(0,356*i)); sheet.paste(rgb(b[i]).resize((640,352),Image.BOX),(650,356*i))
        rgb(b[i]).save(f'{out}/full_{int(t[i]*1000)}.png')
    sheet.save(sys.argv[1])
