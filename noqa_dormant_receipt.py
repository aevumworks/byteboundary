"""Protect explicitly selected nested suppression comments during candidate edits."""
import argparse,hashlib,io,json,re,tokenize
from collections import Counter
from pathlib import Path
DIRECTIVE=re.compile(r"#\s*noqa\s*:\s*([A-Z]+[0-9]+(?:\s*,\s*[A-Z]+[0-9]+)*)",re.I)

def protected(raw,codes):
    if len(raw)>1024*1024 or not codes or any(not re.fullmatch(r"[A-Z]+[0-9]+",x) for x in codes):
        raise ValueError("bounded explicit code roster")
    out=Counter()
    for token in tokenize.tokenize(io.BytesIO(raw).readline):
        if token.type!=tokenize.COMMENT or token.line[:token.start[1]].strip():continue
        # Only a nested directive within a full-line comment; never a string or
        # a normal inline directive. Caller chooses protected rule codes.
        for m in DIRECTIVE.finditer(token.string,1):
            if token.string[1:m.start()].strip() and set(re.findall(r"[A-Z]+[0-9]+",m.group(1).upper())) & set(codes):
                out[token.string]+=1;break
    return out

def review(source,candidate,codes):
    a,b=protected(source,codes),protected(candidate,codes)
    missing=a-b
    return {"matched":not missing,"protected_count":sum(a.values()),"retained_count":sum((a&b).values()),
            "missing":[{"token_sha256":hashlib.sha256(t.encode("utf-8")).hexdigest(),"count":n} for t,n in sorted(missing.items())]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("candidate",type=Path);p.add_argument("--source-sha256",required=True);p.add_argument("--code",action="append",required=True);a=p.parse_args()
    try:
        if any(f.stat().st_size>1024*1024 for f in (a.source,a.candidate)):raise ValueError("input budget")
        raw=a.source.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.source_sha256:raise ValueError("source pin")
        result=review(raw,a.candidate.read_bytes(),a.code)
    except (OSError,ValueError,UnicodeError,tokenize.TokenError,SyntaxError,RecursionError):
        print('{"status":"unavailable"}');return 2
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
