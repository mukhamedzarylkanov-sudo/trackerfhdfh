"""Make one clean Markdown file per book: page markers with book, section and printed page number."""
import re, sys, os
W, OUT = sys.argv[1], sys.argv[2]
TITLES={"sozler":"Sözler","mektubat":"Mektubat","lemalar":"Lem'alar","sualar":"Şualar","asayi_musa":"Asâ-yı Mûsâ",
 "barla":"Barla Lâhikası","kastamonu":"Kastamonu Lâhikası","emirdag":"Emirdağ Lâhikası","tarihce":"Tarihçe-i Hayat",
 "mesnevi":"Mesnevî-i Nuriye","isarat":"İşârâtü'l-İ'caz","muhakemat":"Muhâkemât","sikke":"Sikke-i Tasdik-i Gaybî",
 "iman_kufur":"İman ve Küfür Muvâzeneleri","reshalar":"Reşhalar"}
AR=re.compile(r"[؀-ۿﭐ-﷿ﹰ-﻿][؀-ۿﭐ-﷿ﹰ-﻿ً-ْ\s\d.,:;()«»*-]*")
def clean_line(l):
    l=re.sub(r"[\u200e\u200f\u202a-\u202e]","",l)
    l=AR.sub(" [Arapça] ",l)
    l=re.sub(r"(\[Arapça\]\s*)+","[Arapça] ",l)
    return re.sub(r"\s{2,}"," ",l).strip()
stats=[]; PAGES=[]
for b,title in TITLES.items():
    pages=open(f"{W}/txt/{b}.txt",encoding="utf-8").read().split("\f")
    out=[f"# {title}\n",f"Kaynak: Bediüzzaman Said Nursî, Risale-i Nur Külliyatı, {title} (Şahdamar Yayınları). "
         "Her sayfa başında: [Kitap · Bölüm · s. sayfa numarası] (basılı sayfa numarası).\n"]
    section=""; last=0
    for i,pg in enumerate(pages):
        lines=pg.split("\n"); pno=None; body=[]
        for l in lines:
            if re.search(r"-{15,}",l):
                left,right=[x.strip() for x in re.split(r"-{5,}",l,maxsplit=1)][0], re.split(r"-{5,}",l)[-1].strip()
                if re.fullmatch(r"\d+",right): pno=int(right); section=left.strip(" -") or section
                elif re.fullmatch(r"\d+",left): pno=int(left)
                continue
            body.append(l)
        if pno is None: pno=last+1 if last else None
        if pno: last=pno
        # paragraphs: indented line starts a new paragraph; footnotes: a line with only a number, then its text
        paras=[]; cur=""; foot=False
        for l in body:
            if not l.strip(): continue
            raw=l
            if re.fullmatch(r"\s*\d{1,2}\s*",raw): foot=True; paras.append(cur); cur=f"[Dipnot {raw.strip()}]"; continue
            t=clean_line(raw)
            if not t: continue
            if re.match(r"^\s{3,}",raw) and not foot and cur and not cur.endswith("-"):
                paras.append(cur); cur=t
            else:
                izafet=re.match(r"^(y?[ıiuü])\b",t)             # hüsn-\nü → hüsn-ü (keep the izafet hyphen)
                if cur.endswith("-") and t[:1].islower():
                    cur = cur+t if izafet else cur[:-1]+t
                else: cur = cur+" "+t if cur else t
        paras.append(cur)
        paras=[p.strip() for p in paras if p and p.strip() and p.strip()!="[Arapça]"]
        if not paras: continue
        sec=f" · {section}" if section else ""
        PAGES.append({"b":b,"title":title,"sec":section,"p":pno,"paras":paras})
        out.append(f"\n## [{title}{sec} · s. {pno if pno else '?'}]\n")
        out.extend(p+"\n" for p in paras)
    fn=f"{OUT}/{list(TITLES).index(b)+1:02d}_{b}.md"
    open(fn,"w",encoding="utf-8").write("\n".join(out))
    stats.append((fn,len(pages),os.path.getsize(fn)))
import json; json.dump(PAGES,open(f"{W}/pages.json","w"),ensure_ascii=False)
for s in stats: print(s)
