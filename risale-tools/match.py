import re, sys, collections, json, os, warnings, logging
warnings.filterwarnings("ignore"); logging.disable(logging.CRITICAL)
W=sys.argv[1]
L="A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû"
def low(s): return s.replace("İ","i").replace("I","ı").lower().replace("’","'").replace("‘","'").replace("`","'")
HAT=str.maketrans("âîû","aiu")
# ---------- dictionary
pat=re.compile(r"^(\S[^\s(]*(?: [^\s(]+){0,4}?)\s{2,}(.*)$")
entries=collections.defaultdict(list)   # original headword -> [definition lines]
cur=None
for line in open(f"{W}/txt/LUGAT.txt",encoding="utf-8"):
    line=line.rstrip("\n").replace("\f","")
    m=pat.match(line)
    if m:
        hw=m.group(1).strip()
        hw=re.sub(r"\s+['‘i]$","",hw).replace("- ","-").replace("‘","'")   # OCR fixes: "yâni '", "kuvvet i", "farz- etmek"
        cur=[m.group(2).strip()]
        for h in hw.split(", "):
            h=h.strip().strip(",").strip("-")
            if len(h)>=2 and not re.search(r"\d",h): entries[h].append(cur)
    elif cur is not None and line.strip():
        cur.append(line.strip())
def k0(s): return low(s)
def k1(s): return k0(s).translate(HAT)
def k2(s):  # ayn/hamza: drop apostrophe (a'->â is covered because hats dropped too)
    return k1(s).replace("'","")
def k3(s):  # hyphens/spaces of Arabic article & Persian compounds
    return re.sub(r"[-\s]","",k2(s))
def k4(s):  # final devoicing + geminate
    s=k3(s); s=re.sub(r"(.)\1$",r"\1",s)
    return s[:-1]+{"t":"d","p":"b","ç":"c"}.get(s[-1],s[-1]) if s else s
def k35(s):
    s=k3(s); m=re.match(r"^(.*[aeıioöuü][^aeıioöuü])[ıiuü]([^aeıioöuü])$",s)
    return m.group(1)+m.group(2) if m else "\0"
KEYS=[k0,k1,k2,k3,k35,k4]
idx=[collections.defaultdict(set) for _ in KEYS]
for h in entries:
    for i,f in enumerate(KEYS): idx[i][f(h)].add(h)
def lookup(w):
    for i,f in enumerate(KEYS):
        c=idx[i].get(f(w))
        if c: return i,sorted(c)
    return None,[]
# ---------- books
books=sorted(f[:-4] for f in os.listdir(f"{W}/txt") if f!="LUGAT.txt")
tok=re.compile(rf"[{L}]+(?:[-'’][{L}]+)*")
SUF=set("a e ı i u ü ya ye yı yi yu yü da de ta te dan den tan ten ın in un ün nın nin nun nün la le yla yle dır dir dur dür tır tir ca ce ça çe ları leri lar ler ki dı di du dü ta".split())
lowcnt=collections.Counter(); forms=collections.Counter(); lowerseen=set(); capmid=collections.Counter(); sample={}
for b in books:
    t=open(f"{W}/txt/{b}.txt",encoding="utf-8").read()
    t=re.sub(r"-\n\s*","",t)
    for para in re.split(r"[.!?:]\s+",t):
        ws=tok.findall(para)
        for j,w in enumerate(ws):
            if w.isupper() and len(w)>1: w=low(w)
            forms[w]+=1
            if w[0].isupper() and j>0: capmid[k1(re.sub(r"[’'][^’']+$","",w))]+=1
            if w[0].islower():
                lowcnt[k1(re.sub(r"-y?[ıiuü]$","",re.sub(r"[’'][^’']+$","",w)))]+=1
                bw=re.sub(r"-y?[ıiuü]$","",re.sub(r"[’'][^’']+$","",w)); lowerseen.add(k1(bw))
            elif j>0: capmid[w]+=1
            sample.setdefault(w,b)
import zeyrek; ma=zeyrek.MorphAnalyzer()
NATIVE_POS={"Verb","Pron","Conj","Postp","Det","Ques","Num","Interj","Dup","Punc"}
cache={}
def lemmas(w):
    if w in cache: return cache[w]
    try: an=ma.analyze(w)[0]
    except Exception: an=[]
    if not an: r=("unk",[],None)
    else:
        best=max(an,key=lambda p:(len(p.lemma), p.pos in ("Noun","Adj")))
        lem=list(dict.fromkeys(p.lemma for p in an if len(p.lemma)==len(best.lemma) and p.pos not in NATIVE_POS))
        r=(best.pos,lem,best.lemma)
    cache[w]=r; return r
def cost_pick(w,cand):
    # prefer candidates whose hats/case agree with the book spelling; merge case duplicates
    seen={}; 
    for h in cand: seen.setdefault(low(h),h)
    cand=list(seen.values())
    hats={i for i,ch in enumerate(low(w)) if ch in "âîû"}
    def sc(h):
        hh=low(h); return (-len(hats & {i for i,ch in enumerate(hh) if ch in "âîû"}), hh.count("'"), hh.endswith("'"))
    cand.sort(key=sc)
    top=[h for h in cand if sc(h)==sc(cand[0])]
    return top
stats=collections.Counter(); ex=collections.defaultdict(list); amb=[]
for w,c in forms.most_common():
    if len(w)<3: continue
    base=w.replace("’","'"); rule=[]
    # suffix apostrophe (Turkish): Hakk'a, Kur'ân'ın
    m=re.match(r"^(.*?)'([^']+)$",base)
    if m and low(m.group(2)) in SUF: base=m.group(1); rule.append("ek-kesme")
    m=re.match(rf"^(.+)-(y?[ıiuü])$",base)
    if m: base=m.group(1); rule.append("izafet")
    # proper name: capitalised and never written lowercase anywhere
    if base[0].isupper() and capmid[k1(base)] > 5*lowcnt[k1(base)]:
        tier,c2=lookup(base); c2=[h for h in c2 if h[0].isupper()]
        if c2: stats["özel-isim(sözlükte büyük harfle)"]+=c; continue
        stats["özel-isim → bağlanmadı"]+=c; ex["özel-isim"].append((c,w,"-")); continue
    tier,cand=lookup(base)
    how="doğrudan"
    pos,lem,bl=lemmas(base)
    if pos in ("Verb","Pron","Num","Postp","Punc","Dup") or (pos in ("Conj","Det","Ques","Interj") and tier not in (0,3)):
        stats["Türkçe kelime (fiil/zamir/edat/sayı) → bağlanmadı"]+=c; ex["native"].append((c,w,pos)); continue
    if bl and low(bl)!=low(base) and (tier is None or tier>=1):
        best=(None,[])
        for l in lem:
            t2,c2=lookup(l)
            if t2 is not None and (best[0] is None or t2<best[0]): best=(t2,c2); how=f"ek atıldı → {l}"
        if best[0] is not None: tier,cand=best
        elif tier is not None and tier>=1 and pos!="unk": tier,cand=None,[]
    if cand: cand=cost_pick(base,cand)
    if tier is None: stats["sözlükte yok"]+=c; ex["yok"].append((c,w,"-")); continue
    key=f"T{tier}"; stats[key]+=c
    ex[key].append((c,w,f"{'/'.join(cand[:3])}  [{how}{' +'+'+'.join(rule) if rule else ''}]"))
    if len(cand)>1: amb.append((c,w,cand[:4]))
json.dump({"stats":stats,"ex":{k:v[:400] for k,v in ex.items()},"amb":amb[:400]},open(f"{W}/match_report.json","w"),ensure_ascii=False)
tot=sum(stats.values()); print("total tokens(>=3)",tot)
for k,v in stats.most_common(): print(f"{v*100/tot:5.1f}%  {k}")
