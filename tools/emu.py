"""Runs the original HEAVEN7W.EXE code under Unicorn. Windows is replaced by a few stubs."""
import os,struct,pefile
from unicorn import *
from unicorn.x86_const import *
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
B=0x400000; STUB=0x10000000; HEAP=0x20000000; HEAPSZ=0x08000000; STK=0x30000000
ARGC=dict(GetCommandLineA=0,GetModuleHandleA=1,GlobalAlloc=2,GlobalFree=1,timeGetTime=0,PeekMessageA=5,ExitProcess=1,MessageBoxA=4,SetCursor=1)
class Emu:
    def __init__(s,args='n1',on_frame=None,clock=None):
        pe=pefile.PE(ROOT+'/re/h7w.exe'); img=pe.get_memory_mapped_image()
        u=s.u=Uc(UC_ARCH_X86,UC_MODE_32); s.img=img
        u.mem_map(B,0x40000); u.mem_write(B,bytes(img))
        u.mem_map(STUB,0x10000); u.mem_map(HEAP,HEAPSZ); u.mem_map(STK,0x100000)
        s.brk=HEAP+0x1000; s.allocs=[]
        u.mem_write(HEAP,f'"h7.exe" {args}\0'.encode())
        s.names={}
        k=0
        for d in pe.DIRECTORY_ENTRY_IMPORT:
            for i in d.imports:
                a=STUB+0x100+k*16; k+=1; u.mem_write(a,b'\xc3'*16); u.mem_write(i.address,struct.pack('<I',a))
                s.names[a]=(i.name or b'ord').decode()
        u.hook_add(UC_HOOK_CODE,s._api,begin=STUB,end=STUB+0xffff)
        s.on_frame=on_frame; s.clock=clock or (lambda:0); s.hooks={}
        s.replace(0x40c4eb,s._open); s.replace(0x40c506,lambda e:None); s.replace(0x401565,s._present)
        s.w=s.h=0; s.stopped=None; s.nframe=0
    def r(s,n): return s.u.reg_read(globals()['UC_X86_REG_'+n.upper()])
    def wr(s,n,v): s.u.reg_write(globals()['UC_X86_REG_'+n.upper()],v&0xffffffff)
    def rd(s,a,n=4): return bytes(s.u.mem_read(a,n))
    def d(s,a): return struct.unpack('<I',s.rd(a))[0]
    def f(s,a): return struct.unpack('<f',s.rd(a))[0]
    def wd(s,a,v): s.u.mem_write(a,struct.pack('<I',v&0xffffffff))
    def replace(s,addr,fn,ret=0):
        def h(u,a,sz,_):
            fn(s); s._ret(ret)
        s.u.hook_add(UC_HOOK_CODE,h,begin=addr,end=addr)
    def at(s,addr,fn): s.u.hook_add(UC_HOOK_CODE,lambda u,a,z,_:fn(s),begin=addr,end=addr)
    def _ret(s,args):
        sp=s.r('esp'); s.wr('esp',sp+4+4*args); s.wr('eip',s.d(sp))
    def alloc(s,n):
        a=s.brk; s.brk=(s.brk+n+0xfff)&~0xfff; s.allocs.append((a,n,s.d(s.r('esp')))); assert s.brk<HEAP+HEAPSZ; return a
    def _api(s,u,a,sz,_):
        n=s.names.get(a)
        if n is None: raise Exception(hex(a))
        sp=s.r('esp'); arg=lambda i:s.d(sp+4+4*i); r=0
        if n=='GetCommandLineA': r=HEAP
        elif n=='GlobalAlloc': r=s.alloc(arg(1))
        elif n=='timeGetTime': r=int(s.clock())
        elif n=='PeekMessageA': r=0
        elif n=='ExitProcess': s.stopped='exit'; u.emu_stop(); return
        elif n=='MessageBoxA': print('MSGBOX',s.rd(arg(1),60)); r=1
        elif n not in ARGC: raise Exception('unhandled api '+n)
        s.wr('eax',r); s._ret(ARGC[n])
    def _open(s,_):
        c=s.r('eax'); s.disp=c; s.w,s.h=s.d(c),s.d(c+4)
        s.wd(0x42a404,c); s.wr('eax',0)
    def _present(s,_):
        p=s.r('eax'); s.nframe+=1
        if s.on_frame: s.on_frame(s,p)
    def image(s,p):
        import numpy as np
        a=np.frombuffer(s.rd(s.d(p+0x24),s.w*s.h*4),np.uint8).reshape(s.h,s.w,4)
        return a[:,:,2::-1]
    def run(s,start=0x40168c):
        s.wr('esp',STK+0xff000); s.wd(STK+0xff000,STUB+0xfff0)
        try: s.u.emu_start(start,0)
        except UcError as e:
            print('ERR',e,'eip',hex(s.r('eip')),{k:hex(s.r(k)) for k in('eax','ebx','ecx','edx','esi','edi','ebp','esp')}); raise
