import json, sys, re, collections
W=sys.argv[1]
o=json.load(open(f"{W}/links.json")); r=json.load(open(f"{W}/roots.json"))
d2=set(e["w"] for e in json.load(open(f"{W}/lugat2.json")))
HAT=str.maketrans("âîû","aiu")
# lemma-level totals
lem=collections.Counter(); ex={}
for w,v in o.items():
    if v.get("st")=="ok" and len(v["hw"])==1:
        h=v["hw"][0]; lem[(h,v["t"],v["src"][0])]+=v["n"]; ex.setdefault((h,v["t"],v["src"][0]),w)
A=[(n,ex[k],k[0]) for k,n in lem.items() if k[1] in (1,4,5) and k[2]=="D1" and k[0] not in d2]
A.sort(reverse=True)
print("A. word links not confirmed by dictionary 2"); [print(f"  {n:5d}  {w:14s} → {h}") for n,w,h in A[:18]]
U=collections.Counter(); uc={}
for w,v in o.items():
    if v.get("st")=="modern-unlinked":
        k=w.lower(); U[k]+=json.load(open(f"{W}/forms.json")).get(w,0) if False else 1; uc[k]=v["cand"]
print("\nB. ambiguous")
for w,v in sorted(o.items(),key=lambda x:-x[1].get("n",0)):
    if v.get("st")=="ok" and len(v["hw"])>1: print(f"  {v['n']:5d}  {w:14s} → {' / '.join(v['hw'])}")
def common(a,b): return len(set(a)&set(b))
print("\nC. root conflicts (dictionary note vs Arabic spelling)")
for n,k,rt,rf,s in r["doubt"]:
    if common(rt,rf)<=1: print(f"  {n:5d}  {k:12s} note: {s:10s} ({rf})  Arabic spelling: {rt}")
