"""Link every word form in the books to dictionary entries (D1 big lugat, D2 lugat with Arabic spelling)."""
import re, sys, json, collections, os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.CRITICAL)
W=sys.argv[1]
L="A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû"
def low(s): return s.replace("İ","i").replace("I","ı").lower().replace("’","'").replace("‘","'").replace("`","'")
HAT=str.maketrans("âîû","aiu")
def k0(s): return low(s).strip()
def k1(s): return k0(s).translate(HAT)
def k2(s): return k1(s).replace("'","")
def k3(s): return re.sub(r"[-\s]","",k2(s))
def k4(s):  # Turkish vowel insertion in Arabic roots: vakit=vakt, akıl=akl, sabır=sabr
    s=k3(s); m=re.match(r"^(.*[aeıioöuü][^aeıioöuü])[ıiuü]([^aeıioöuü])$",s)
    return m.group(1)+m.group(2) if m else "\0"
def g(s): return re.sub(r"(.)\1$",r"\1",k3(s))          # geminate: mühimm -> mühim, hakk -> hak
def k5q(s):  # query: final devoicing reversed: mektup -> mektub, cevap -> cevab
    s=g(s); return s[:-1]+{"t":"d","p":"b","ç":"c","k":"ğ"}.get(s[-1],s[-1]) if s else s
# (index function, query function) per tier; T4/T5 are one-way: only book words get Turkish spelling undone
KEYS=[(k0,k0),(k1,k1),(k2,k2),(k3,k3),(k3,k4),(g,k5q)]
# ---------- D1
pat=re.compile(r"^(\S[^\s(]*(?: [^\s(]+){0,4}?)\s{2,}(.*)$")
D1=collections.defaultdict(list); cur=None
for line in open(f"{W}/txt/LUGAT.txt",encoding="utf-8"):
    line=line.rstrip("\n").replace("\f","")
    m=pat.match(line)
    if m:
        hw=re.sub(r"\s+['‘i]$","",m.group(1).strip()).replace("- ","-").replace("‘","'")
        cur={"d":[m.group(2).strip()]}
        for h in hw.split(", "):
            h=h.strip().strip(",").strip("-")
            if len(h)>=2 and not re.search(r"\d",h): D1[h].append(cur)
    elif cur is not None and line.strip(): cur["d"].append(line.strip())
D2=collections.defaultdict(list)
for e in json.load(open(f"{W}/lugat2.json",encoding="utf-8")): D2[e["w"]].append(e)
idx=[collections.defaultdict(set) for _ in KEYS]
for src,D in (("D1",D1),("D2",D2)):
    for h in D:
        for i,(f,_) in enumerate(KEYS):
            kk=f(h)
            if kk and kk!="\0": idx[i][kk].add((src,h))
def d2def(h): return " ".join(e["m"] for e in D2.get(h,[]))
def lookup(w):
    hits=[]
    for i,(_,f) in enumerate(KEYS):
        kk=f(w)
        c=idx[i].get(kk) if kk and kk!="\0" else None
        if c: hits.append((i,sorted(c)))
    if not hits: return None,[]
    t,c=hits[0]
    if not any(x[0]=="D2" or x[1] in D2 for x in c):        # rule: dictionary 2 confirmation beats a closer D1-only look-alike
        for t2,c2 in hits[1:]:
            if t2<=t+2:
                d2c=[x for x in c2 if x[0]=="D2" or x[1] in D2]
                if d2c: return t2,d2c
    if t==1 and len(w)<=4 and not re.search("[âîû]",w) and not any(x[0]=="D2" or x[1] in D2 for x in c):
        return None,[]                                       # rule: short hat-less word needs dictionary 2 to accept a hat
    return t,c
# ---------- morphology
import zeyrek; ma=zeyrek.MorphAnalyzer()
cache={}
def analyse(w):
    if w not in cache:
        try: an=[p for p in ma.analyze(w)[0] if p.pos!="Unk"]   # 'Unk' = analyser does not know the word
        except Exception: an=[]
        cache[w]=an
    return cache[w]
def is_modern(w):  # the word itself is a lemma of modern Turkish
    return any(k1(p.lemma)==k1(w) for p in analyse(w))
NATIVE={"Verb","Pron","Num","Postp","Punc","Dup"}
SOFT={"Conj","Det","Ques","Interj"}
# ---------- books
books=sorted(f[:-4] for f in os.listdir(f"{W}/txt") if f!="LUGAT.txt")
tok=re.compile(rf"[{L}]+(?:[-'’][{L}]+)*")
SUF=set("a e ı i u ü ya ye yı yi yu yü da de ta te dan den tan ten ın in un ün nın nin nun nün la le yla yle dır dir dur dür tır tir ca ce ça çe ları leri lar ler ki dı di du dü ya ye yı yi ndan nden nda nde na ne".split())
forms=collections.Counter(); capmid=collections.Counter(); lowcnt=collections.Counter()
def strip_suffix_apos(w):
    m=re.match(r"^(.*?)'([^']+)$",w.replace("’","'"))
    return (m.group(1),True) if m and low(m.group(2)) in SUF else (w.replace("’","'"),False)
for b in books:
    t=re.sub(r"-\n\s*","",open(f"{W}/txt/{b}.txt",encoding="utf-8").read())
    for sent in re.split(r"[.!?:;\n]\s*\n?|\s{3,}",t):
        for j,w in enumerate(tok.findall(sent)):
            if w.isupper() and len(w)>1: w=low(w)
            forms[w]+=1
            base=re.sub(r"-y?[ıiuü]$","",strip_suffix_apos(w)[0])
            if w[0].isupper() and j>0: capmid[k0(base)]+=1
            if w[0].islower(): lowcnt[k0(base)]+=1
def pick(book, cands, tier):
    """tie-break: prefer D2 entries, hats agreeing with the book, no extra apostrophes."""
    hats={i for i,ch in enumerate(k0(book)) if ch in "âîû"}
    def score(c):
        src,h=c; hh=k0(h)
        return ( -len(hats & {i for i,ch in enumerate(hh) if ch in "âîû"}),
                 0 if src=="D2" or (h in D2) else 1,
                 hh.count("'") - k0(book).count("'"), hh.endswith("'"), h[0].isupper())
    cands=sorted(cands,key=score); best=score(cands[0])
    top=[c for c in cands if score(c)[:3]==best[:3]]
    seen={}
    for c in top: seen.setdefault(k3(c[1]),c)          # same word written with/without hyphen, space, capital -> one
    return list(seen.values())
import time; T0=time.time(); print('setup done',flush=True)
out={}; why=collections.Counter()
for n_,(w,c) in enumerate(forms.items()):
    if len(w)<3: continue
    base,sap=strip_suffix_apos(w); iz=False
    m=re.match(r"^(.+)-(y?[ıiuü])$",base)
    if m: base,iz=m.group(1),True
    if base[0].isupper() and capmid[k0(base)]>5*lowcnt[k0(base)] and not any(p.lemma[:1].islower() and k0(p.lemma)==k0(base) and lowcnt[k0(base)]>0 for p in analyse(base)):
        tier,cands=lookup(base); cands=[x for x in cands if x[1][0].isupper()]
        if not cands: out[w]={"st":"name"}; why["name"]+=c; continue
    else:
        an=analyse(base)
        tier,cands=lookup(base)
        if an:
            bestan=max(an,key=lambda p:(len(p.lemma),p.pos in("Noun","Adj")))
            pos=bestan.pos
            if any(p.pos in ("Pron","Postp") for p in an): pos="Pron"
            if pos in NATIVE or (pos in SOFT and tier not in (0,3)):
                out[w]={"st":"native","pos":pos}; why["native"]+=c; continue
            lem=[p.lemma for p in an if len(p.lemma)==len(bestan.lemma) and p.pos not in NATIVE]
            if k1(bestan.lemma)!=k1(base) and (tier is None or tier>=1):
                bt,bc=None,[]
                for l in dict.fromkeys(lem):
                    t2,c2=lookup(l)
                    if t2 is not None and (bt is None or t2<bt): bt,bc=t2,c2
                if bt is not None: tier,cands=bt,bc
                elif tier is not None and tier>=2: tier,cands=None,[]
            # modern Turkish word + fuzzy tier: accept only if D2 meaning names the modern word
            mw=bestan.lemma if is_modern(bestan.lemma) else (base if is_modern(base) else None)
            if tier in (2,4) and mw:
                ok=[x for x in cands if re.search(rf"\b{re.escape(k1(mw))}\b",k1(d2def(x[1])))]
                if not ok: out[w]={"st":"modern-unlinked","cand":[x[1] for x in cands][:3]}; why["modern-unlinked"]+=c; continue
                cands=ok
    if tier is None: out[w]={"st":"none"}; why["none"]+=c; continue
    top=pick(base,cands,tier)
    out[w]={"st":"ok","t":tier,"hw":[x[1] for x in top],"src":[x[0] for x in top],"iz":iz,"sap":sap,"n":c}
    why[f"T{tier}"]+=c
    if len(top)>1: why["  (ambiguous)"]+=c
json.dump(out,open(f"{W}/links.json","w"),ensure_ascii=False)
json.dump({k:v for k,v in forms.items()},open(f"{W}/forms.json","w"),ensure_ascii=False)
tot=sum(v for k,v in why.items() if not k.startswith(" "))
for k,v in sorted(why.items()): print(f"{v*100/tot:5.1f}%  {k}")
