"""Verify extracted translator notes in a trusted PO catalog against approval."""
import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path

MAX_BYTES=4*1024*1024
MAX_MESSAGES=10000

def roster(records):
    if type(records) is not list or len(records)>MAX_MESSAGES:
        raise ValueError("bounded record list required")
    result={}
    for row in records:
        if type(row) is not dict or set(row)!={"ids","context","auto_comments"}:
            raise ValueError("unknown record fields")
        ids,ctx,notes=row["ids"],row["context"],row["auto_comments"]
        if type(ids) is not list or len(ids) not in (1,2) or any(type(i) is not str or not i or len(i)>4096 for i in ids):
            raise ValueError("one singular or singular/plural id pair required")
        if ctx is not None and (type(ctx) is not str or len(ctx)>4096):
            raise ValueError("literal optional context required")
        if type(notes) is not list or len(notes)>256 or any(type(n) is not str or len(n)>4096 for n in notes):
            raise ValueError("bounded extracted notes required")
        key=(tuple(ids),ctx)
        if key in result:raise ValueError("duplicate approved or parsed message")
        result[key]=notes
    return result

def review(approved,observed):
    a,b=roster(approved),roster(observed)
    def key_json(k):return {"ids":list(k[0]),"context":k[1]}
    def ordered(keys):return sorted(keys,key=lambda k:(k[0],k[1] is not None,k[1] or ""))
    missing=[key_json(k) for k in ordered(a.keys()-b.keys())]
    extra=[key_json(k) for k in ordered(b.keys()-a.keys())]
    changed=[{**key_json(k),"expected":a[k],"observed":b[k]} for k in ordered(a.keys()&b.keys()) if a[k]!=b[k]]
    return {"approved_messages":len(a),"observed_messages":len(b),"missing":missing,"extra":extra,
            "changed_notes":changed,"matched":not(missing or extra or changed)}

def bounded(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("input byte cap exceeded")
    return raw

def capture(raw):
    from babel.messages.pofile import read_po
    catalog=read_po(BytesIO(raw),abort_invalid=True)
    rows=[]
    for m in catalog:
        if m.id=="":continue  # header, not a translatable message
        rows.append({"ids":list(m.id) if isinstance(m.id,(tuple,list)) else [m.id],
                     "context":m.context,"auto_comments":list(m.auto_comments)})
        if len(rows)>MAX_MESSAGES:raise ValueError("message cap exceeded")
    roster(rows)
    return rows

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("po",type=Path)
    p.add_argument("--require-approved-sha256",required=True)
    a=p.parse_args(argv)
    try:
        raw=bounded(a.approved)
        if hashlib.sha256(raw).hexdigest()!=a.require_approved_sha256:
            raise ValueError("approval byte pin mismatch")
        result=review(json.loads(raw),capture(bounded(a.po)))
    except Exception as exc:
        print(json.dumps({"status":"unavailable","reason":type(exc).__name__}));return 2
    print(json.dumps(result,ensure_ascii=True,sort_keys=True));return 0 if result["matched"] else 1
if __name__=="__main__":raise SystemExit(main())
