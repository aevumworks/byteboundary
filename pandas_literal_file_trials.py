"""Check real native results against an independent pinned edit policy."""
import hashlib
import itertools
import json
from pathlib import Path
import tempfile
import pandas as pd

from literal_replace_file_review import review
from pandas_literal_budget_replay import TEXTS, PATTERNS, DTYPES, COUNTS, reference


def main():
    counts={"match":0,"different":0,"unavailable":0}
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/"批准 计划.json"
        observed=Path(tmp)/"实际 输出.json"
        rows=[{"id":str(i),"text":t} for i,t in enumerate(TEXTS)]
        for dtype,pattern,count,case in itertools.product(DTYPES,PATTERNS,COUNTS,(True,False)):
            plan={"pattern":pattern,"replacement":"X","count":count,"case":case,"rows":rows}
            source.write_bytes(json.dumps(plan,ensure_ascii=False).encode("utf-8"))
            pin=hashlib.sha256(source.read_bytes()).hexdigest()
            actual=pd.Series(TEXTS,dtype=dtype).str.replace(pattern,"X",n=count,case=case,regex=False)
            result=[None if pd.isna(t) else t for t in actual]
            output=[{"id":str(i),"text":t} for i,t in enumerate(result)]
            observed.write_bytes(json.dumps(output,ensure_ascii=False).encode("utf-8"))
            before=observed.read_bytes()
            receipt=review(source,observed,pin)
            expected=[reference(t,pattern,"X",count,case) for t in TEXTS]
            differences=[i for i,(a,b) in enumerate(zip(expected,result)) if a!=b]
            assert receipt["status"] == ("different" if differences else "match")
            assert receipt["changed_positions"] == differences
            assert not receipt["missing_positions"] and not receipt["extra_positions"] and not receipt["order_changed"]
            assert observed.read_bytes()==before and hashlib.sha256(source.read_bytes()).hexdigest()==pin
            counts[receipt["status"]]+=1
    assert counts=={"match":129,"different":15,"unavailable":0}
    print(json.dumps({"pandas":pd.__version__,**counts},sort_keys=True))


if __name__=="__main__":
    main()
