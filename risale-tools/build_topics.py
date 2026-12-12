"""Topic index (BM25-ranked main pages + sections) and extractive section summaries."""
import re, sys, json, collections, math
W, OUT = sys.argv[1], sys.argv[2]
HAT=str.maketrans("âîû","aiu")
def low(s): return s.replace("İ","i").replace("I","ı").lower().replace("’","'")
def k3(s): return re.sub(r"[-'\s]","",low(s).translate(HAT))
L="A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû"; tok=re.compile(rf"[{L}]+(?:[-'’][{L}]+)*")
pages=json.load(open(f"{W}/pages.json")); links=json.load(open(f"{W}/links.json"))
roots=json.load(open(f"{W}/roots.json"))["families"]
# ---- topics: label -> seed words (modern/Ottoman spellings); root families are added automatically
TOPICS={
 "Tevhid (Allah'ın birliği)":"tevhid vahdet vâhid vahdâniyet ehad ehadiyet şirk müşrik",
 "Allah'ın isimleri (Esmâ-i Hüsnâ)":"esmâ esmâ-i hüsnâ isim tecelli cilve rahîm rahmân hakîm kadîr",
 "Haşir ve âhiret":"haşir haşr âhiret ahiret kıyamet mahşer ba's dirilme ebedî ebediyet",
 "Nübüvvet ve Peygamber (a.s.m.)":"nübüvvet peygamber resûl risâlet nebi mucize mu'cize ahmed muhammed",
 "Kur'ân'ın mucizeliği":"kur'ân i'caz icaz mucize âyet sûre belâgat fesâhat",
 "Kader ve cüz-i ihtiyârî":"kader takdir kaza cüz-i ihtiyârî ihtiyar irade mukadderat",
 "İman ve imanın hakikatleri":"iman îmân mümin tahkikî taklidî erkân-ı imaniye",
 "Küfür ve inkâr":"küfür kâfir inkâr dalâlet tabiat tabiiyyun ilhad",
 "Ölüm ve kabir":"ölüm mevt kabir berzah ecel vefat",
 "Namaz ve ibadet":"namaz salât ibadet ubudiyet secde rükû abdest",
 "Şükür":"şükür şükr nimet hamd minnet",
 "Sabır, musibet ve hastalık":"sabır sabr musibet hastalık maraz belâ şikâyet",
 "İhlâs":"ihlâs ihlas riya samimiyet rıza-yı ilâhî",
 "Uhuvvet ve tesanüd":"uhuvvet kardeşlik tesanüd ittifak ittihad muhabbet",
 "Nefis ve nefs-i emmâre":"nefis nefs nefs-i emmâre heva hevâ enâniyet ene",
 "Ene ve insan mahiyeti":"ene mahiyet insan fıtrat cihazat letaif kalp akıl ruh",
 "Gençlik ve ihtiyarlık":"gençlik genç ihtiyar ihtiyarlık şeyhuhet şebab",
 "Hapis ve çile (Risale'nin tarihi)":"hapis hapishane mahkeme zindan mahpus sürgün",
 "Risale-i Nur ve hizmet":"risale-i nur hizmet talebe şâkird neşir kudsî",
 "İçtimaî hayat ve siyaset":"siyaset cemiyet içtimaî hürriyet meşrutiyet medeniyet",
 "Tabiat ve sebepler":"tabiat sebep esbâb tesadüf kuvvet tesir",
 "Kâinat ve yaratılış":"kâinat mevcudat masnû sanat halk hilkat mahlûk",
 "Rahmet ve şefkat":"rahmet şefkat merhamet ikram ihsan",
 "Melekler ve ruhanîler":"melek melâike ruhânî cin şeytan",
 "Velâyet ve tasavvuf":"velâyet veli tarikat tasavvuf keşif keramet",
 "Dua":"dua niyaz münâcât istiğfar",
 "Tefekkür":"tefekkür tezekkür mütalaa ibret",
 "Hz. Âdem, Hz. Mûsâ ve diğer peygamberler":"âdem mûsâ îsâ ibrahim nuh süleyman yûsuf davud",
 "Ramazan ve oruç":"ramazan oruç savm iftar",
 "Ehl-i sünnet ve sahabe":"ehl-i sünnet sahabe sahâbe hulefâ-i râşidîn mezhep",
 "Ahir zaman ve deccal":"ahirzaman âhirzaman deccal süfyan mehdi",
}
# ---- normalised page vocab: book words -> dictionary headword (k3), plus raw k3 tokens
hwk={}
for w,v in links.items():
    if v.get("st")=="ok": hwk[w]=k3(v["hw"][0])
fam_of={}
for r,mem in roots.items():
    for m in mem: fam_of[k3(m)]=r
def page_terms(pg):
    ws=tok.findall(" ".join(pg["paras"])); c=collections.Counter()
    for w in ws:
        c[k3(w)]+=1
        h=hwk.get(w) or hwk.get(low(w))
        if h and h!=k3(w): c[h]+=1
    return c,len(ws)
PT=[page_terms(p) for p in pages]; N=len(pages); avg=sum(n for _,n in PT)/N
df=collections.Counter()
for c,_ in PT: df.update(c.keys())
def expand(seeds):
    # seeds only (root families pulled in unrelated words: haşir -> haşerat); hyphenated seeds count as one term
    return {k3(s) for s in seeds.split() if len(k3(s))>=4}
def bm25(c,n,terms,k1=1.4,b=0.75):
    s=0.0
    for t in terms:
        f=c.get(t,0)
        if not f: continue
        idf=math.log(1+(N-df[t]+0.5)/(df[t]+0.5))
        s+=idf*f*(k1+1)/(f+k1*(1-b+b*n/avg))
    return s
def ref(i): p=pages[i]; return f"{p['title']}{(' · '+p['sec']) if p['sec'] else ''} · s. {p['p'] if p['p'] else '?'}"
out=["# Konu İndeksi (Topic index)\n",
     "Her konu için: en önemli sayfalar (konunun en yoğun işlendiği yerler, BM25 sırasıyla), konunun geçtiği başlıca bölümler, "
     "ve konuyla ilgili kelimeler. Bir konu sorulduğunda önce buraya bakın, sonra sadece listelenen sayfaları açın.\n"]
for label,seeds in TOPICS.items():
    terms=expand(seeds)
    SKIP=("FİHRİST","İÇİNDEKİLER","İNDEKS")
    sc=sorted(((bm25(c,n,terms),i) for i,(c,n) in enumerate(PT) if not any(x in (pages[i]["sec"] or "") for x in SKIP)),reverse=True)
    top=[i for s,i in sc[:8] if s>0]
    secs=collections.Counter()
    for s,i in sc[:300]:
        if s>0: secs[(pages[i]["title"],pages[i]["sec"] or "(Giriş)")]+=s
    out.append(f"\n## {label}\n")
    out.append("- **Anahtar kelimeler:** "+", ".join(sorted(terms))[:400])
    out.append("- **En önemli sayfalar:**")
    out+= [f"  {n}. [{ref(i)}]" for n,i in enumerate(top,1)]
    out.append("- **Başlıca bölümler:** "+"; ".join(f"{t} · {s}" for (t,s),_ in secs.most_common(8)))
open(f"{OUT}/18_konu_indeksi.md","w",encoding="utf-8").write("\n".join(out)+"\n")
# ---- extractive section summaries (TF-IDF centrality)
sent_split=re.compile(r"(?<=[.!?…])\s+(?=[“\"A-ZÇĞİÖŞÜÂÎÛ])")
sums=["# Bölüm Özetleri (kitabın kendi cümleleriyle)\n",
      "Her bölümden, bölümü en iyi temsil eden 3–4 cümle (otomatik seçildi, kelimesi kelimesine, sayfa numarasıyla). "
      "Bir bölümün ne anlattığı sorulduğunda önce buraya bakın.\n"]
cur=None; groups=collections.OrderedDict()
for i,p in enumerate(pages): groups.setdefault((p["title"],p["sec"] or "(Giriş)"),[]).append(i)
lastbook=None
for (title,sec),idx in groups.items():
    if title!=lastbook: sums.append(f"\n# {title}\n"); lastbook=title
    sc=collections.Counter()
    for i in idx: sc.update(PT[i][0])
    def w(t): return math.log(N/df[t]) if df[t] else 0
    cands=[]
    for i in idx:
        for para in pages[i]["paras"]:
            if para.startswith("[Dipnot") or "[Arapça]" in para: continue
            for s in sent_split.split(para):
                if not (70<=len(s)<=330): continue
                ts=[k3(x) for x in tok.findall(s)]
                if len(ts)<8: continue
                score=sum(sc[t]*w(t) for t in set(ts) if df[t]<N*0.3)/ (len(set(ts))**0.6)
                cands.append((score,i,s))
    best=sorted(cands,reverse=True)[:4]
    if not best: continue
    ps=[pages[i]["p"] for i in idx if pages[i]["p"]]
    sums.append(f"\n## {title} · {sec} ({'s. '+str(min(ps))+'–'+str(max(ps)) if ps else ''})\n")
    for s,i,t in sorted(best,key=lambda x:x[1]): sums.append(f"- “{t.strip()}” [s. {pages[i]['p']}]")
open(f"{OUT}/19_bolum_ozetleri.md","w",encoding="utf-8").write("\n".join(sums)+"\n")
print("topics",len(TOPICS),"sections summarised",sum(1 for x in sums if x.startswith('\n## ')))
