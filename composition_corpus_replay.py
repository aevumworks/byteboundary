"""Replay all two-chunk cuts against pinned Unicode 15 NFC/NFKC expectations."""
import argparse
import hashlib
import json
from pathlib import Path
import unicodedata as ud

from decomposition_corpus_replay import SHA
from stream_compose import CompositionStream, CarryBudgetExceeded


def replay(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA or ud.unidata_version!="15.0.0":
        raise ValueError("requires pinned Unicode 15.0 data and matching runtime database")
    totals={form:{"whole_inputs":0,"cuts":0,"mismatches":0,"maximum_retained_scalars":0}
            for form in ("NFC","NFKC")}
    rows=0
    for line in raw.decode("utf-8").splitlines():
        body=line.split("#",1)[0].strip()
        if not body or body.startswith("@"):continue
        fields=body.split(";")
        if len(fields)!=6 or fields[-1].strip():raise ValueError("invalid corpus row")
        cols=["".join(chr(int(c,16)) for c in f.split()) for f in fields[:5]]
        rows+=1
        for i,source in enumerate(cols):
            for form,t in totals.items():
                expected=cols[1 if i<=2 else 3] if form=="NFC" else cols[3]
                t["whole_inputs"]+=1
                for cut in range(len(source)+1):
                    stream=CompositionStream(form)
                    actual=stream.feed(source[:cut])+stream.feed(source[cut:])+stream.finish()
                    t["cuts"]+=1
                    t["mismatches"]+=actual!=expected
                    t["maximum_retained_scalars"]=max(t["maximum_retained_scalars"],stream.max_pending)
    left="\u1100\u1161";right="\u11a8"
    naive=ud.normalize("NFC",left)+ud.normalize("NFC",right)
    expected=ud.normalize("NFC",left+right)
    exact=CompositionStream("NFC",3)
    limited=CompositionStream("NFC",2)
    limited.feed(left)
    try:limited.feed(right)
    except CarryBudgetExceeded:refused=True
    else:refused=False
    return {"unicode_data":ud.unidata_version,"source_sha256":SHA,"rows":rows,"forms":totals,
            "hangul_control":{"naive_matches":naive==expected,"budget_2_refused":refused,
                              "budget_3_matches":exact.feed(left)+exact.feed(right)+exact.finish()==expected}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",type=Path)
    print(json.dumps(replay(p.parse_args().corpus),indent=2,sort_keys=True))
