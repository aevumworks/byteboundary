"""Independent exact literal filename roster check, not smart-case matching."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

LIMIT=1024*1024

def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("duplicate JSON key")
        result[key]=value
    return result

def review(plan,raw):
    if not isinstance(plan,dict) or set(plan)!={"literal","paths"}:raise ValueError("plan shape")
    literal=plan["literal"];paths=plan["paths"]
    if type(literal) is not str or not literal or "/" in literal or "\0" in literal:raise ValueError("literal basename fragment")
    def path_ok(p):
        return type(p) is str and p.startswith("./") and "\0" not in p and "\\" not in p and all(x not in ("",".","..") for x in p[2:].split("/"))
    if not isinstance(paths,list) or not 1<=len(paths)<=4096 or not all(path_ok(p) for p in paths) or len(set(paths))!=len(paths):
        raise ValueError("unique explicit relative roster")
    if len(raw)>LIMIT or (raw and not raw.endswith(b"\0")):raise ValueError("NUL-delimited output required")
    actual=[] if not raw else raw[:-1].decode("utf-8").split("\0")
    if not all(path_ok(p) for p in actual) or len(set(actual))!=len(actual):raise ValueError("invalid or duplicate delivery path")
    expected={p for p in paths if literal in p.rsplit("/",1)[-1]}
    found=set(actual)
    return {"matched":expected==found,"missing":sorted(expected-found),"unexpected":sorted(found-expected)}

def read(path):
    with path.open("rb") as f:raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError("input budget")
    return raw

def main(args=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("output",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args(args)
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan digest")
        report=review(json.loads(raw,object_pairs_hook=unique),read(a.output));print(json.dumps(report,ensure_ascii=True));return int(not report["matched"])
    except (ValueError,OSError,TypeError,RecursionError) as exc:
        print(json.dumps({"unavailable":str(exc)}));return 2
if __name__=="__main__":sys.exit(main())
