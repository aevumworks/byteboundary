"""Compare literal file-match results against a bounded approved text roster."""
import argparse
import hashlib
import json
from pathlib import Path

LIMIT = 4 * 1024 * 1024


def load(path, pin=None):
    with Path(path).open("rb") as f:
        raw = f.read(LIMIT+1)
    if len(raw) > LIMIT or (pin is not None and hashlib.sha256(raw).hexdigest() != pin):
        raise ValueError("evidence size or pin")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate member")
            result[k]=v
        return result
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique)


def paths(values):
    if not isinstance(values,list) or len(values)>4096:
        raise ValueError("bounded path roster required")
    result=set()
    for p in values:
        if (not isinstance(p,str) or not 1<=len(p)<=512 or "\\" in p
                or any(x in ("",".","..") for x in p.split("/"))
                or any(ord(c)<32 for c in p) or p in result):
            raise ValueError("ordinary unique relative path labels required")
        result.add(p)
    return result


def review(plan, observed):
    if not isinstance(plan,dict) or set(plan)!={"literal","selected","texts"}:
        raise ValueError("explicit trust and selection required")
    query, texts=plan["literal"],plan["texts"]
    if not isinstance(query,str) or not 1<=len(query)<=1024 or "\n" in query or "\r" in query or "\0" in query:
        raise ValueError("single-line literal required")
    if not isinstance(texts,dict) or len(texts)>4096:
        raise ValueError("bounded embedded texts required")
    available=paths(list(texts))
    selected=paths(plan["selected"])
    if not selected<=available:
        raise ValueError("missing selected source text")
    if any(not isinstance(t,str) or len(t)>65536 or "\0" in t for t in texts.values()):
        raise ValueError("bounded text required")
    expected={p for p in selected if query in texts[p]}
    hits=paths(observed)
    return dict(scope="literal_file_hit_roster",matched=hits==expected,
                expected=sorted(expected), missing=sorted(expected-hits),
                extra=sorted(hits-expected), selected_count=len(selected))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan");p.add_argument("observed");p.add_argument("--require-plan-sha256",required=True)
    a=p.parse_args()
    try:r=review(load(a.plan,a.require_plan_sha256),load(a.observed))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"file roster evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])


if __name__=="__main__":raise SystemExit(main())
