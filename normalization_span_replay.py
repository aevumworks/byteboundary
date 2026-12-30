"""Actual CPython normalized whole-text matching versus raw scalar and byte spans."""
import json,unicodedata
from normalization_span_receipt import locate

CASES=[('composed','e\u0301 é é','é'),('ligature','ﬃ fi ffi','fi'),('full-ligature','ﬃ ffi','ffi'),('reorder','a\u0315\u0300 a\u0300\u0315','à'),('reorder-whole','a\u0315\u0300 a\u0300\u0315','à\u0315'),('hangul','가 가','가'),('width','Ａ A Ａ','A'),('emoji','🦤e\u0301 🦤é','é'),('isolated-part','e\u0301','e')]


def replay():
    rows=[]
    for name,s,q in CASES:
        for form in ('NFC','NFKC'):
            r=locate(s.encode(),q.encode(),form)
            n=lambda t:unicodedata.normalize(form,t)
            w=n(s);needle=n(q);naive=0
            for k in range(len(w)-len(needle)+1):
                if w[k:k+len(needle)]==needle and n(s[k:k+len(needle)])==needle:naive+=1
            rows.append({'case':name,'form':form,'normalized_hits':r['normalized_hits'],'unmapped_hits':r['unmapped_hits'],'spans':r['spans'],'naive_valid_slices':naive})
    return {'unicode_version':unicodedata.unidata_version,'cases':rows,'normalized_hits':sum(r['normalized_hits'] for r in rows),'unmapped_hits':sum(r['unmapped_hits'] for r in rows)}
if __name__=='__main__':print(json.dumps(replay(),sort_keys=True,indent=2))
