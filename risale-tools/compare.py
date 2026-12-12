import re, sys, collections, json, os
W=sys.argv[1]
# ---- dictionary headwords
heads=collections.OrderedDict()
pat=re.compile(r"^(\S[^\s(]*(?: [^\s(]+){0,4}?)\s{2,}(.*)$")
for line in open(f"{W}/txt/LUGAT.txt",encoding="utf-8"):
    line=line.rstrip("\n").replace("\f","")
    m=pat.match(line)
    if not m: continue
    hw=m.group(1).strip()
    for h in hw.split(", "):
        h=h.strip().rstrip(",")
        if len(h)<2 or re.search(r"\d",h): continue
        heads.setdefault(h,line.strip()[:110])
print("headwords:",len(heads),file=sys.stderr)
def norm(s):
    s=s.lower().replace("’","'").replace("‘","'")
    s=s.replace("â","a").replace("î","i").replace("û","u").replace("İ","i").replace("ı","i")
    return re.sub(r"[-'\s]","",s)
def norm_keep_hat(s):
    s=s.lower().replace("’","'").replace("‘","'")
    return re.sub(r"[-'\s]","",s)
dn=collections.defaultdict(set)
for h in heads: dn[norm(h)].add(h)
# ---- book tokens
books=[f for f in os.listdir(f"{W}/txt") if f!="LUGAT.txt"]
tok=re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîûÊêÔô]+(?:[-'’][A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîûÊêÔô]+)*")
cnt=collections.Counter(); where={}
for b in books:
    t=open(f"{W}/txt/{b}",encoding="utf-8").read()
    t=re.sub(r"-\n\s*","",t)  # join line-break hyphenation
    for w in tok.findall(t):
        cnt[w]+=1; where.setdefault(w,b[:-4])
res=collections.defaultdict(list)
for w,c in cnt.items():
    if len(w)<4: continue
    n=norm(w)
    if n not in dn: continue
    cands=dn[n]
    if w in cands or w.lower() in {x.lower() for x in cands}: continue
    for h in cands:
        kind=[]
        if w.replace("-","")!=w and h.replace("-","")!=h and w!=h: pass
        a=w.lower().replace("’","'"); b=h.lower()
        if a.replace("-","")!=a or b.replace("-","")!=b:
            if a.replace("-","")==b.replace("-","") : kind.append("tire")
        if "'" in a or "'" in b:
            if a.replace("'","")==b.replace("'",""): kind.append("kesme")
        if not kind:
            if norm_keep_hat(a)!=norm_keep_hat(b): kind.append("şapka/karışık")
            else: kind.append("karışık")
        res["+".join(kind)].append((c,w,h,where[w],heads[h]))
for k,v in res.items():
    v.sort(reverse=True)
    print(f"\n=== {k}: {len(v)} pairs")
    for c,w,h,b,d in v[:25]: print(f"{c:5d}  book:{w:22s} lugat:{h:22s} [{b}]  {d[:70]}")
