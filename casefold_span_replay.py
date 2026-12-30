"""Native CPython casefold search: folded positions vs original byte spans."""
import json,unicodedata
from casefold_span_receipt import locate

CASES=[("ascii","ABab","ab"),("sharp-s","aßA SS","ss"),("partial-sharp-s","ßs","s"),
       ("expansion-prefix","ß xy XY","xy"),("ligature","ﬃ fi ffi","fi"),
       ("dotted-I","İ i I","i"),("sigma","Σσς","σ"),("emoji","🦤ß🦤ss","ss"),
       ("combining","é e\u0301 É","é")]

def run():
    rows=[]
    for name,s,q in CASES:
        needle=q.casefold();f=s.casefold();i=0;naive=[]
        while True:
            k=f.find(needle,i)
            if k<0:break
            naive.append(s[k:k+len(needle)].casefold()==needle);i=k+1
        r=locate(s.encode(),q.encode())
        if not all(s.encode()[a:b].decode().casefold()==needle for a,b in r["spans"]):
            raise ValueError("invalid original span")
        rows.append({"case":name,"folded_hits":r["folded_hits"],"naive_valid_slices":sum(naive),
                     "exact_spans":r["spans"],"partial_fold_hits":r["partial_fold_hits"]})
    return {"unicode_version":unicodedata.unidata_version,"cases":rows}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
