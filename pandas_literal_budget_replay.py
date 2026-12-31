"""Literal ASCII case/count controls; no non-ASCII equivalence claim."""
import itertools
import json
import re
import pandas as pd

TEXTS = ["AaAa", "aaa", "ABCabcx", "x.x.X", "a\\a\\A", "", None]
PATTERNS = ("a", "A", "ab", ".", "\\", "notfound")
DTYPES = ("object","string[python]","string[pyarrow]")
COUNTS = (-1,0,1,2)

def reference(s, pattern, replacement, count, case):
    if s is None:
        return None
    if count == 0:
        return s
    if case:
        return s.replace(pattern,replacement,count)
    # Explicit literal, case-insensitive reference on ASCII, not replacement-template syntax.
    return re.sub(re.escape(pattern), lambda _:replacement, s, count=0 if count < 0 else count, flags=re.I|re.ASCII)

def main():
    records=[]
    for dtype,pattern,count,case in itertools.product(DTYPES,PATTERNS,COUNTS,(True,False)):
        s=pd.Series(TEXTS,dtype=dtype)
        expected=[reference(t,pattern,"X",count,case) for t in TEXTS]
        out=s.str.replace(pattern,"X",n=count,case=case,regex=False)
        got=[None if pd.isna(x) else x for x in out]
        rows=[i for i,(a,b) in enumerate(zip(expected,got)) if a!=b]
        assert str(s.dtype)==str(out.dtype)
        records.append(dict(dtype=dtype,pattern=pattern,count=count,case=case,expected=expected,actual=got,different=rows))
    print(json.dumps({"pandas":pd.__version__,"calls":len(records),"different_calls":sum(bool(r["different"]) for r in records),"rows":records},indent=2))
if __name__=="__main__":
    main()
