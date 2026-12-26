"""Cut the data section out of the user's own unpacked copy of the demo (re/h7w.exe)."""
import os,pefile
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
m=pefile.PE(R+'/re/h7w.exe').get_memory_mapped_image()
os.makedirs(R+'/blood/data',exist_ok=True)
open(R+'/blood/data/h7.bin','wb').write(m[0x10000:0x2a408])
