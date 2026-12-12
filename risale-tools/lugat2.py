import re, sys, json, collections
W=sys.argv[1]
t=open(f"{W}/txt2_LUGAT2.txt",encoding="utf-8").read()
t=re.sub(r"[‎‏‪-‮]","",t)
# join: entries start with a number at line start (sometimes number on its own line)
lines=[l.rstrip() for l in t.split("\n")]
recs=[];cur=None
for l in lines:
    s=re.sub(r"\s*\[\s*\]\s*$","",l).strip()
    m=re.match(r"^(\d+)\s*(.*)$",s)
    if m and int(m.group(1))<200000:
        if cur: recs.append(cur)
        cur=[m.group(2)]
    elif cur is not None and s: cur.append(s)
if cur: recs.append(cur)
ents=[]
pat=re.compile(r"^(.+?)\s*\(([AFTİLRYÇMEP\.\-\s]+)\)\s*\[\s*(.*?)\s*\]\s*(.*)$")
pat2=re.compile(r"^(.+?)\s*\[\s*([؀-ۿ\s]+)\s*\]\s*(.*)$")
bad=0
for r in recs:
    s=" ".join(x for x in r if x).strip()
    s=re.sub(r"\s{2,}"," ",s)
    m=pat.match(s)
    if m:
        w,orig,ar,mean=m.groups()
    else:
        m=pat2.match(s)
        if not m:
            mm=re.match(r"^(\S+(?: \S+)?) \(([^)]*)\)\s*(.*)$",s)
            if mm: w,orig,mean=mm.groups(); ar=""
            else: bad+=1; continue
        else: w,ar,mean=m.groups(); orig=""
    ar=re.sub(r"[^؀-ۿ ]","",ar).strip()
    num=re.match(r"^(\d)\s*\[?\s*",ar)
    w=re.sub(r"\s+-\s*","-",w.strip())
    ents.append({"w":w,"o":orig.replace(" ",""),"ar":ar,"m":mean.strip()})
print("records",len(recs),"parsed",len(ents),"unparsed",bad)
json.dump(ents,open(f"{W}/lugat2.json","w"),ensure_ascii=False)
idx=collections.defaultdict(list)
HAT=str.maketrans("âîûÂÎÛ","aiuAIU")
for e in ents:
    k=e["w"].lower().replace("’","'").translate(HAT).replace("'","").replace("-","").replace(" ","")
    idx[k].append(e)
for q in "vakit vakt tam sair harika tarif rica ceza hakka adam edip beni nasıl iman mesele sanat nimet şey bazı mühim sebep mektup kitap hadsiz had saat arzu garip azap".split():
    print(f"{q:8s}", [(e['w'],e['o'],e['ar'],e['m'][:35]) for e in idx.get(q,[])][:3])
