"""Group dictionary words into Arabic root families.
Source 1: big lugat notes like '(a.i. emn'den)'.  Source 2: root extracted from lugat-2 Arabic spelling."""
import re, sys, json, collections
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from roots_common import ar_root
W=sys.argv[1]
HAT=str.maketrans("âîû","aiu")
def key(s): return re.sub(r"[-'’\s]","",s.lower().replace("İ","i").replace("I","ı").translate(HAT))
def ex(s): return s.lower().replace("İ","i").replace("I","ı").replace("’","'").strip()
links=json.load(open(f"{W}/links.json",encoding="utf-8"))
used=collections.Counter()
for f,v in links.items():
    if v.get("st")=="ok":
        for h in v["hw"]: used[ex(h)]+=v["n"]
# D1 notes
pat=re.compile(r"^(\S[^\s(]*(?: [^\s(]+){0,4}?)\s{2,}(.*)$")
note=re.compile(r"\(a\.[^)]*?\b([^\s(),.;]+?)['’](?:den|dan|ten|tan)\b")
srcs=collections.defaultdict(list); d1def={}
for line in open(f"{W}/txt/LUGAT.txt",encoding="utf-8"):
    m=pat.match(line.rstrip("\n").replace("\f",""))
    if not m: continue
    for h in m.group(1).split(", "):
        h=h.strip().strip(",-")
        d1def.setdefault(ex(h),(h,m.group(2)[:90]))
        n=note.search(m.group(2))
        if n: srcs[ex(h)].append(ex(n.group(1)))
# D2 Arabic roots (computed first so notes can be chosen by agreement)
d2=json.load(open(f"{W}/lugat2.json",encoding="utf-8"))
aroot={}; d2e={}
for e in d2:
    if e["o"].startswith("A") and e["ar"]:
        r=ar_root(e["ar"]); 
        if r: aroot.setdefault(key(e["w"]),r)
    d2e.setdefault(ex(e["w"]),e)
# pick, for each word, the note whose source word has the same Arabic root (else the first)
src={}
for k,lst in srcs.items():
    r=aroot.get(key(k))
    pick=[x for x in lst if r and aroot.get(key(x))==r]
    src[k]=(pick or lst)[0]
# families from D1 notes; follow chains (a->b->c)
def top(k,seen=()):
    s=src.get(k); 
    return top(s,seen+(k,)) if s and s not in seen and s!=k else k
fam=collections.defaultdict(set)
for k in src: fam[top(k)].add(k)
for f in list(fam): fam[f].add(f)
# family Arabic root = majority of members' roots
froot={}
for f,mem in fam.items():
    rs=collections.Counter(aroot[key(m)] for m in mem if key(m) in aroot)
    if rs: froot[f]=rs.most_common(1)[0][0]
# merge families sharing the same Arabic root, then add D2-only words by root
byroot=collections.defaultdict(set)
for f,r in froot.items(): byroot[r]|=fam[f]
for f,mem in fam.items():
    if f not in froot: byroot["?"+f]|=mem
from roots_common import ar_norm
WEAK=set("اويءىة")
arsp={}; nkey=collections.Counter(key(e["w"]) for e in d2 if e["ar"]); arex={}
for e in d2:
    if e["ar"]:
        arex.setdefault(ex(e["w"]),ar_norm(e["ar"].split()[0]))
        if nkey[key(e["w"])]==1: arsp[key(e["w"])]=ar_norm(e["ar"].split()[0])   # only unambiguous spellings
allsp=collections.defaultdict(set)
for e in d2:
    if e["ar"]: allsp[key(e["w"])].add(ar_norm(e["ar"].split()[0]))
def spell(m): return arex.get(ex(m)) or arsp.get(key(m))
def any_fits(root,m): return any(fits(root,sp) for sp in allsp.get(key(m),()) ) 
def strong(root):
    out=[]
    for c in root:
        if c not in WEAK and (not out or out[-1]!=c): out.append(c)   # doubled letter is written once (shadda)
    return out
def fits(root,sp):
    it=iter(sp); return all(c in it for c in strong(root))
allroots=[r for r in byroot if not r.startswith("?") and len(r)==3]
moved=[]
for f in list(fam):
    rf=froot.get(f)
    if not rf: continue
    for m in list(fam[f]):
        sp=spell(m)
        if not sp or fits(rf,sp) or any_fits(rf,m): continue     # a homograph spelling that fits keeps the note
        opts=[r for r in allroots if len(strong(r))==3 and fits(r,sp)]
        tr=aroot.get(key(m))
        new=opts[0] if len(opts)==1 else (tr if tr in opts else None)   # move only when the choice is clear
        if new:
            byroot[rf].discard(m); byroot[new].add(m); moved.append((used[m],m,rf,new))
print("notes corrected by Arabic spelling:",len(moved))
for x in sorted(moved,reverse=True)[:12]: print("   ",x)
doubt=[]
for k in list(used):
    r=aroot.get(key(k))
    if not r: continue
    if k in src and froot.get(top(k)) and froot[top(k)]!=r and spell(k) and not fits(froot[top(k)],spell(k)) and not any(k==x[1] for x in moved):
        doubt.append((used[k],k,r,froot[top(k)],top(k))); continue
    if k not in src: byroot[r].add(k)
# keep only words used in the books, families with >=2 used words
final={}
for r,mem in byroot.items():
    u=sorted((m for m in mem if used[m]),key=lambda m:-used[m])
    if len(u)>=2: final[r]=u
json.dump({"families":final,"doubt":sorted(doubt,reverse=True)},open(f"{W}/roots.json","w"),ensure_ascii=False)
print("families:",len(final),"words in families:",sum(len(v) for v in final.values()),"doubtful:",len(doubt))
def show(k): 
    e=d2e.get(k); return e["w"] if e else d1def.get(k,(k,))[0]
for r in sorted(final,key=lambda r:-sum(used[m] for m in final[r]))[:12]:
    print(" ",r,"→"," · ".join(show(m) for m in final[r][:10]))
print("doubtful:"); [print("  ",x) for x in sorted(doubt,reverse=True)[:15]]
