import re
from nltk.stem.isri import ISRIStemmer
_s=ISRIStemmer()
def ar_norm(w):
    w=re.sub(r"[ً-ْٰـ]","",w)            # harakat, tatweel
    w=w.replace("ی","ي").replace("ى","ي").replace("ک","ك").replace("گ","ك").replace("ﻻ","لا")
    w=re.sub(r"[ؤئأإآ]","ا",w)
    w=re.sub(r"ه$","ة",w)
    return w
def ar_root(word):
    w=ar_norm(word.split()[0]) if word.strip() else ""
    if not w: return None
    r=_s.stem(w)
    r=re.sub(r"^ا(?=..$)","ء",r) if len(r)==3 else r
    return r if 3<=len(r)<=4 else None
