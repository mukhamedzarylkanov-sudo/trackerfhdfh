"""Fast-access structures for the Claude Project:
   - per page 'Kelimeler' line (hard words + short meaning)  -> no separate dictionary lookups
   - concordance: every dictionary word -> where it occurs    -> one search answers 'where is X'
   - fihrist: sections with page ranges and key words         -> navigation without searching the books
   - two-word izafet expressions (hüsn-ü zan) indexed as units"""
import re, sys, json, collections, math
W, OUT = sys.argv[1], sys.argv[2]
HAT=str.maketrans("âîû","aiu")
def low(s): return s.replace("İ","i").replace("I","ı").lower().replace("’","'")
def k3(s): return re.sub(r"[-'\s]","",low(s).translate(HAT))
def g(s): return re.sub(r"(.)\1$",r"\1",s)
def ckey(a,b):   # izafet vowel follows vowel harmony (hüsn-i / hüsn-ü), last word may be doubled (zann/zan)
    a=re.sub(r"-y?[ıiuü]$","",low(a).replace("’","'")); return g(k3(a)+"|"+k3(b))
L="A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû"; tok=re.compile(rf"[{L}]+(?:[-'’][{L}]+)*")
pages=json.load(open(f"{W}/pages.json")); links=json.load(open(f"{W}/links.json"))
d2=json.load(open(f"{W}/lugat2.json"))
for w,v in list(links.items()):                                # Hak rule
    if v.get("st")=="name" and re.sub(r"[’'].*$","",w) in ("Hak","Hakk"): links[w]={"st":"ok","hw":["Hak"]}
# ---- short meanings
def shorten(m):
    m=re.sub(r"^\([^)]*\)\s*","",m.strip()); m=re.sub(r"^1\.\s*","",m)
    m=re.split(r"\s2\.|;|\(bkz",m)[0].strip(" .,")
    return m[:45]
D2s={}
for e in d2: D2s.setdefault(low(e["w"]),shorten(e["m"]))
D2k=collections.defaultdict(set)
for e in d2: D2k[k3(e["w"])].add(shorten(e["m"]))
pat=re.compile(r"^(\S[^\s(]*(?: [^\s(]+){0,4}?)\s{2,}(.*)$")
D1s={}; comp={}
for line in open(f"{W}/txt/LUGAT.txt",encoding="utf-8"):
    m=pat.match(line.rstrip("\n").replace("\f",""))
    if not m: continue
    for h in m.group(1).split(", "):
        h=h.strip().strip(",-")
        if len(h)<2: continue
        D1s.setdefault(low(h),shorten(m.group(2)))
        mm=re.fullmatch(rf"([{L}']+-(?:y?[ıiuü])) ([{L}'-]+)",h)
        if mm: comp.setdefault(ckey(mm.group(1),mm.group(2)),h)   # izafet expressions
def mean(h):
    m2=D2s.get(low(h))
    if m2 and k3(m2)==k3(h) and D1s.get(low(h)): return D1s[low(h)]     # D2 only repeats the modern spelling
    return m2 or (next(iter(D2k[k3(h)])) if len(D2k.get(k3(h),()))==1 else None) or D1s.get(low(h)) or ""
glossary=set(re.findall(r"^## (.+)$",open(f"{OUT}/16_lugat.md",encoding="utf-8").read(),re.M))
# ---- scan pages
page_hw=[]; df=collections.Counter(); occ=collections.defaultdict(list)
for i,pg in enumerate(pages):
    text=" ".join(pg["paras"]); ws=tok.findall(text); c=collections.Counter()
    for w in ws:
        v=links.get(w) or links.get(low(w))
        if v and v.get("st")=="ok":
            for h in v["hw"][:1]:
                if h in glossary: c[h]+=1
    for a,b in zip(ws,ws[1:]):                                   # hüsn-ü zann, Resûl-i Ekrem
        if re.search(r"-y?[ıiuü]$",a):
            for bb in (b, re.sub(r"(?:'|’).*$","",b)):
                h=comp.get(ckey(a,bb))
                if h: c[h]+=1; break
    page_hw.append(c)
    for h in c: df[h]+=1; occ[h].append(i)
N=len(pages)
def ref(i): p=pages[i]; return p["title"], p["p"]
# ---- 1) book files with Kelimeler line
COMMON=max(60,int(N*0.08))
files=collections.defaultdict(list); titles={}
for i,pg in enumerate(pages):
    c=page_hw[i]
    hard=sorted((h for h in c if df[h]<=COMMON and mean(h)),key=lambda h:-(c[h]*math.log(N/df[h])))[:12]
    sec=f" · {pg['sec']}" if pg["sec"] else ""
    block=[f"\n## [{pg['title']}{sec} · s. {pg['p'] if pg['p'] else '?'}]\n"]
    if hard: block.append("Kelimeler: "+"; ".join(f"{h} = {mean(h)}" for h in hard)+"\n")
    block+= [p+"\n" for p in pg["paras"]]
    files[pg["b"]].append("\n".join(block)); titles[pg["b"]]=pg["title"]
order=["sozler","mektubat","lemalar","sualar","asayi_musa","barla","kastamonu","emirdag","tarihce","mesnevi","isarat","muhakemat","sikke","iman_kufur","reshalar"]
for n,b in enumerate(order,1):
    head=(f"# {titles[b]}\n\nKaynak: Bediüzzaman Said Nursî, Risale-i Nur Külliyatı, {titles[b]} (Şahdamar Yayınları). "
          "Her sayfa: [Kitap · Bölüm · s. basılı sayfa no], ardından 'Kelimeler:' satırı (o sayfadaki zor kelimeler ve kısa anlamları), sonra metnin aynısı.\n")
    open(f"{OUT}/{n:02d}_{b}.md","w",encoding="utf-8").write(head+"".join(files[b]))
# ---- 2) concordance lines into the lügat
def where(h):
    by=collections.OrderedDict()
    for i in occ[h]:
        t,p=ref(i); by.setdefault(t,[]).append(p)
    if df[h]>120: return "; ".join(f"{t} ({len(ps)} sayfa)" for t,ps in by.items())+" — çok yaygın kelime"
    return "; ".join(f"{t} s. "+", ".join(str(p) for p in ps) for t,ps in by.items())
lug=open(f"{OUT}/16_lugat.md",encoding="utf-8").read().split("\n## ")
outl=[lug[0]]
for ent in lug[1:]:
    h=ent.split("\n",1)[0].strip()
    if occ.get(h): ent=ent.rstrip("\n")+f"\n- **Geçtiği yerler:** {where(h)}\n"
    outl.append(ent)
extra=[]
for h in sorted((h for h in occ if h in comp.values() and h not in glossary),key=k3):
    extra.append(f"\n## {h}\n\n- **Lügat-1:** {D1s.get(low(h),'')}\n- **Geçtiği yerler:** {where(h)}\n")
open(f"{OUT}/16_lugat.md","w",encoding="utf-8").write("\n## ".join(outl)+"".join(extra))
# ---- 3) fihrist
fi=["# Fihrist (İçindekiler ve Konu Haritası)\n","Her kitabın bölümleri, sayfa aralığı ve o bölümün anahtar kelimeleri. Önce burada bölümü bulun, sonra o sayfalara bakın.\n"]
for b in order:
    fi.append(f"\n## {titles[b]}\n")
    secs=collections.OrderedDict()
    for i,pg in enumerate(pages):
        if pg["b"]!=b: continue
        secs.setdefault(pg["sec"] or "(Giriş)",[]).append(i)
    for s,idx in secs.items():
        ps=[pages[i]["p"] for i in idx if pages[i]["p"]]
        c=collections.Counter()
        for i in idx: c.update(page_hw[i])
        key=sorted((h for h in c if df[h]<=COMMON*3),key=lambda h:-(c[h]*math.log(N/df[h])))[:10]
        rng=f"s. {min(ps)}–{max(ps)}" if ps else ""
        fi.append(f"- **{s}** ({rng}): {', '.join(key)}")
open(f"{OUT}/00_fihrist.md","w",encoding="utf-8").write("\n".join(fi)+"\n")
print("pages",N,"compound expressions found",sum(1 for h in occ if h in comp.values()),"glossary words with locations",sum(1 for h in occ if h in glossary))
