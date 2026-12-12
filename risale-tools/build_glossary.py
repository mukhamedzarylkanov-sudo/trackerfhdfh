"""Combined dictionary of words used in the books: both lugats, Arabic spelling, origin, root family, book forms."""
import re, sys, json, collections
sys.path.insert(0, __import__("os").path.dirname(__file__))
W, OUT = sys.argv[1], sys.argv[2]
HAT=str.maketrans("âîû","aiu")
def ex(s): return s.lower().replace("İ","i").replace("I","ı").replace("’","'").strip()
def key(s): return re.sub(r"[-'’\s]","",ex(s).translate(HAT))
links=json.load(open(f"{W}/links.json")); roots=json.load(open(f"{W}/roots.json"))
d2=json.load(open(f"{W}/lugat2.json"))
D2x=collections.defaultdict(list); D2k=collections.defaultdict(list)
for e in d2: D2x[ex(e["w"])].append(e); D2k[key(e["w"])].append(e)
pat=re.compile(r"^(\S[^\s(]*(?: [^\s(]+){0,4}?)\s{2,}(.*)$")
D1=collections.defaultdict(list); cur=None
for line in open(f"{W}/txt/LUGAT.txt",encoding="utf-8"):
    line=line.rstrip("\n").replace("\f","")
    m=pat.match(line)
    if m:
        hw=re.sub(r"\s+['‘i]$","",m.group(1).strip()).replace("- ","-").replace("‘","'")
        cur=[m.group(2).strip()]
        for h in hw.split(", "):
            h=h.strip().strip(",").strip("-")
            if len(h)>=2: D1[ex(h)].append(cur)
    elif cur is not None and line.strip(): cur.append(line.strip())
# Hak rule: Hakk'a, Hakk'ın, Hak'tan ... = Hak (Allah)
for w,v in links.items():
    b=re.sub(r"[’'].*$","",w)
    if v.get("st")=="name" and b in ("Hak","Hakk"): links[w]={"st":"ok","t":0,"hw":["Hak"],"src":["D1"],"n":v.get("n",0)}
forms=json.load(open(f"{W}/forms.json"))
use=collections.defaultdict(collections.Counter)
for w,v in links.items():
    if v.get("st")=="ok":
        for h in v["hw"]: use[h][w]+=forms.get(w,v.get("n",0))
fam_of={}
for r,mem in roots["families"].items():
    for m in mem: fam_of.setdefault(m,r)
def d1text(h):
    out=[]
    for ent in D1.get(ex(h),[]):
        t=" ".join(ent); t=re.sub(r"\s{2,}"," ",t)
        out.append(t[:500]+("…" if len(t)>500 else ""))
    return out
def d2ents(h):
    e=D2x.get(ex(h)) or (D2k.get(key(h)) if len(D2k.get(key(h),[]))==1 else [])
    return e or []
lines=["# Risale-i Nur Lügati (kitaplarda geçen kelimeler)\n",
"İki lügatin birleşimi: Lügat-1 (Osmanlıca-Türkçe Sözlük, geniş) ve Lügat-2 (Osmanlıca-Türkçe Sözlük, Arapça yazılışlı). "
"Her kelimede: köken (A. Arapça, F. Farsça, T. Türkçe), Arapça yazılış, kök ailesi, anlamlar ve kitaplarda geçen şekilleri (parantezde geçiş sayısı). "
"Birden fazla anlam grubu varsa (“Anlam A / Anlam B”) bunlar farklı kelimelerdir; cümleye göre doğru olanı seçilir.\n"]
n=0; skipped=0
for h in sorted(use,key=lambda x:key(x)):
    d1=d1text(h); e2=d2ents(h)
    tags=" ".join(d1)[:12]
    if re.match(r"^\(t\.",tags) and not e2: skipped+=1; continue          # plain Turkish entries: no gloss needed
    tot=sum(use[h].values())
    lines.append(f"\n## {h}\n")
    if e2:
        for e in e2:
            o=f"{e['o']} " if e["o"] else ""
            lines.append(f"- **Lügat-2:** {o}{e['ar']} — {e['m']}")
    if d1:
        lab=["A","B","C","D","E"]
        for i,t in enumerate(d1[:5]):
            lines.append(f"- **Lügat-1{(' Anlam '+lab[i]) if len(d1)>1 else ''}:** {t}")
    r=fam_of.get(ex(h)) or fam_of.get(h)
    if r:
        mem=[m for m in roots["families"][r] if m!=ex(h)][:12]
        lines.append(f"- **Kök:** {r.lstrip('?')} → {', '.join(mem)}")
    fs=", ".join(f"{w} ({c})" for w,c in use[h].most_common(8))
    lines.append(f"- **Kitaplarda:** {tot} defa — {fs}")
    n+=1
open(f"{OUT}/16_lugat.md","w",encoding="utf-8").write("\n".join(lines)+"\n")
# root families file
rl=["# Kök Aileleri (Arapça kökler)\n","Aynı Arapça kökten gelen ve kitaplarda geçen kelimeler. Kök harfleri Arapça yazılmıştır.\n"]
def short(m):
    e=d2ents(m)
    if e: return e[0]["m"][:60]
    d=d1text(m); return re.sub(r"^\([^)]*\)\s*","",d[0])[:60] if d else ""
for r,mem in sorted(roots["families"].items(),key=lambda x:-len(x[1])):
    if r.startswith("?"): continue
    rl.append(f"\n## {r}\n"); rl+= [f"- {m}: {short(m)}" for m in mem]
open(f"{OUT}/17_kok_aileleri.md","w",encoding="utf-8").write("\n".join(rl)+"\n")
print("glossary entries",n,"skipped plain-Turkish",skipped)
