"""Compact linear disassembly of the unpacked h7w.exe .text. usage: disasm.py [start end]"""
import capstone,pefile,re,sys,os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','re')
pe=pefile.PE(R+'/h7w.exe'); mem=pe.get_memory_mapped_image(); B=0x400000
imp={i.address:i.name.decode() if i.name else f'ord{i.ordinal}' for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports}
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
T0,T1=0x401000,0x401000+0xdbc9
def sweep():
    a=T0;out=[]
    while a<T1:
        n=0
        for i in md.disasm(mem[a-B:T1-B],a): out.append((i.address,i.size,i.mnemonic,i.op_str)); n=1; a=i.address+i.size
        if a<T1: out.append((a,1,'db',hex(mem[a-B]))); a+=1
    return out
def main():
    import pickle
    cov=set()
    if os.environ.get('LIVE'):
        for a,n in pickle.load(open(R+'/ref/cov.pkl','rb')).items(): cov.update(range(a,a+n))
    skip=0
    ins=sweep(); starts={x[0] for x in ins}; tg=set()
    for a,s,m,o in ins:
        for h in re.findall(r'0x4[0-9a-f]{5}',o):
            v=int(h,16)
            if v in starts: tg.add(v)
    for off in range(0x410000-B,len(mem)-3):
        v=int.from_bytes(mem[off:off+4],'little')
        if v in starts and T0<v<T1: tg.add(v)
    lo,hi=(int(x,16) for x in sys.argv[1:3]) if len(sys.argv)>2 else (T0,T1)
    for a,s,m,o in ins:
        if not lo<=a<hi: continue
        if cov and a not in cov:
            skip+=1; continue
        if skip: print(f' ~{skip}'); skip=0
        for k,v in imp.items(): o=o.replace(hex(k),v)
        o=o.replace('dword ptr ','').replace('byte ptr ','b:').replace('word ptr ','w:').replace('qword ptr ','q:').replace(' + ','+').replace(' - ','-').replace(', ',',').replace('0x4','4') if False else re.sub(r'dword ptr ','',o).replace('qword ptr ','q:').replace('byte ptr ','b:').replace('word ptr ','w:').replace(' + ','+').replace(' - ','-').replace(', ',',').replace('0x','')
        print((f'{a:x}: ' if a in tg else ' ')+m+' '+o)
main()
