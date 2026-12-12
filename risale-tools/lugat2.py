"""Parse dictionary 2 (Excel-made PDF): number, word, (origin), [Arabic], meaning."""
import re, sys, json, collections
W=sys.argv[1]
t=open(f"{W}/txt2_LUGAT2.txt",encoding="utf-8").read()
t=re.sub(r"[‎‏‪-‮]","",t)
t=re.sub(r"(?<=[A-Za-zçğışüâîû])ِ(?=[A-Za-zçğışüâîû])","ö",t)   # OCR: ö came out as Arabic kasra
recs=[];cur=None;last=0
for l in t.split("\n"):
    s=re.sub(r"\s*\[\s*\]\s*$","",l.rstrip()).strip()
    m=re.match(r"^(\d+)(?:\s+(.*))?$",s)
    if m and 0 < int(m.group(1))-last <= 3:   # entry numbers increase one by one; "5.özsuyu" is a meaning
        last=int(m.group(1))
        if cur: recs.append(cur)
        cur=[m.group(2) or ""]
    elif cur is not None and s: cur.append(s)
if cur: recs.append(cur)
AR=r"[؀-ۿ][؀-ۿ\s]*"
VERB=r"(etmek|olmak|edilmek|eylemek|kılmak|bulunmak|edinmek|getirmek|gelmek|olunmak|kalmak|vermek|almak|düşmek|görmek|çekmek|tutmak|eylemek)"
ents=[];bad=[]
for r in recs:
    s=re.sub(r"\s{2,}"," "," ".join(r)).strip()
    ar=" ".join(x.strip() for x in re.findall(AR,s)).strip()
    s2=re.sub(AR," ",s); s2=re.sub(r"\[\s*(\d)?\s*\[?|\]"," ",s2); s2=re.sub(r"\s{2,}"," ",s2).strip()
    m=re.match(r"^(.+?)\s*\(([AFTİLRYÇMEP\.\-\s>]+)\)\s*(.*)$",s2)
    if m: w,o,mean=m.groups(); o=o.replace(" ","")
    else:
        m=re.match(rf"^(.+? {VERB})\s+(.*)$",s2) or re.match(r"^(\S+\s*-\s*[ıiuü]\s+\S+)\s+(.*)$",s2)
        if not m:
            m2=re.match(r"^([^\[\]]+?)\s*\[",s)
            if not m2: bad.append(s); continue
            w=m2.group(1); mean=s2[len(w):] if s2.startswith(w) else s2.split(" ",len(w.split()))[-1]; o=""
        else: w,mean=m.group(1),m.groups()[-1]; o=""
    w=re.sub(r"\s*-\s*","-",w).strip(" .;")
    mean=re.sub(r"^\.\s*","",mean).strip()
    mean=re.sub(r"(?<!\d)(\d)\s*\.(?=\S)",r" \1. ",mean).strip()   # "1 .ait" -> "1. ait"
    if not w or not mean: bad.append(s); continue
    ents.append({"w":w,"o":o,"ar":ar,"m":mean})
json.dump(ents,open(f"{W}/lugat2.json","w"),ensure_ascii=False,indent=0)
print("records",len(recs),"parsed",len(ents),"unparsed",len(bad))
for b in bad[:12]: print("  ?",b[:100])
for e in ents[300:306]+[x for x in ents if x["w"].startswith(("nefs-i","gayr-i","tevdî"))][:4]: print(e)
