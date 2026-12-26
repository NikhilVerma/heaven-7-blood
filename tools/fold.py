"""Fold unrolled repeats and join lines: fold.py in.asm > out"""
import re,sys
L=[l.strip() for l in open(sys.argv[1])]
norm=[re.sub(r'\[(e?[a-ds][ixp]?)?[^\]]*\]',lambda m:re.sub(r'\+?\b[0-9a-f]+\b(?=\])','#',m[0]),l) for l in L]
out=[];i=0
while i<len(L):
    best=None
    for n in range(5,90):
        r=1
        while norm[i+r*n:i+r*n+n]==norm[i:i+n] and i+r*n+n<=len(L): r+=1
        if r>=3 and any(True for _ in [0]): 
            if best is None or r*n>best[0]*best[1]: best=(r,n)
    if best:
        r,n=best; out.append(f'<<x{r}'); out+=L[i:i+n]; out.append('>> next:'+' | '.join(x for x,y in zip(L[i+n:i+2*n],L[i:i+n]) if x!=y)); i+=r*n
    else: out.append(L[i]); i+=1
s='';lines=[]
for l in out:
    if re.match(r'^[0-9a-f]{6}: |^<<|^~',l) or len(s)>150:
        if s: lines.append(s)
        s=l
    else: s=(s+'; '+l) if s else l
    if l.startswith('>>') or re.match(r'(.*: )?(ret|jmp)\b',l): lines.append(s); s=''
if s: lines.append(s)
print('\n'.join(lines).replace('mm','m'))
