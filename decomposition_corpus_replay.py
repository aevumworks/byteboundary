"""Replay every two-chunk cut of all five columns of official Unicode 15 conformance data."""
import argparse
import hashlib
import json
from pathlib import Path
import unicodedata as ud
from stream_decompose import CarryBudgetExceeded, DecompositionStream

SHA="fb9ac8cc154a80cad6caac9897af55a4e75176af6f4e2bb6edc2bf8b1d57f326"


def replay(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA or ud.unidata_version!="15.0.0":
        raise ValueError("requires pinned Unicode 15.0 data and matching runtime database")
    totals={form:{"whole_inputs":0,"cuts":0,"mismatches":0,"maximum_retained_nonstarters":0}
            for form in ("NFD","NFKD")}
    rows=0
    for line in raw.decode("utf-8").splitlines():
        body=line.split("#",1)[0].strip()
        if not body or body.startswith("@"):continue
        fields=body.split(";")
        if len(fields)!=6 or fields[-1].strip():raise ValueError("invalid corpus row")
        cols=["".join(chr(int(c,16)) for c in f.split()) for f in fields[:5]]
        rows+=1
        for i,source in enumerate(cols):
            for form in totals:
                expected=cols[2 if i<=2 else 4] if form=="NFD" else cols[4]
                t=totals[form];t["whole_inputs"]+=1
                for cut in range(len(source)+1):
                    stream=DecompositionStream(form,4096)
                    actual=stream.feed(source[:cut])+stream.feed(source[cut:])+stream.finish()
                    t["cuts"]+=1
                    t["mismatches"]+=actual!=expected
                    t["maximum_retained_nonstarters"]=max(t["maximum_retained_nonstarters"],stream.max_pending)
    # A lower-class mark arriving late must move before all 4096 acute marks.
    left="a"+"\u0301"*4096;right="\u0323"
    naive=ud.normalize("NFD",left)+ud.normalize("NFD",right)
    expected=ud.normalize("NFD",left+right)
    bounded=DecompositionStream("NFD",4096)
    bounded.feed(left)
    try:bounded.feed(right)
    except CarryBudgetExceeded:refused=True
    else:refused=False
    exact=DecompositionStream("NFD",4097)
    return {"unicode_data":ud.unidata_version,"source_sha256":SHA,"rows":rows,"forms":totals,
            "late_mark_control":{"naive_matches":naive==expected,"budget_4096_refused":refused,
                                 "budget_4097_matches":exact.feed(left)+exact.feed(right)+exact.finish()==expected}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("corpus",type=Path)
    print(json.dumps(replay(p.parse_args().corpus),indent=2))
