"""Read-only exact byte roster acceptance for POSIX relative NUL path lists."""
import argparse,hashlib,json,re
from collections import Counter
from pathlib import Path
from literal_filename_receipt import unique,read

def path_ok(path):
    return (type(path) is bytes and path.startswith(b"./") and b"\0" not in path
            and all(x not in (b"",b".",b"..") for x in path[2:].split(b"/")))

def expected(plan):
    if type(plan) is not dict or set(plan)!={"relative_path_hex"}:
        raise ValueError("approved path-hex roster")
    values=plan["relative_path_hex"]
    if type(values) is not list or len(values)>4096:raise ValueError("bounded roster")
    result=[]
    for item in values:
        if type(item) is not str or not re.fullmatch(r"(?:[0-9a-f]{2}){1,4096}",item):
            raise ValueError("canonical lowercase byte hex")
        path=bytes.fromhex(item)
        if not path_ok(path):raise ValueError("relative paths with ./ prefix")
        result.append(path)
    if len(set(result))!=len(result):raise ValueError("duplicate approved path")
    return result

def parse(raw):
    if type(raw) is not bytes or len(raw)>1024*1024 or (raw and not raw.endswith(b"\0")):
        raise ValueError("bounded NUL-terminated list")
    paths=raw[:-1].split(b"\0") if raw else []
    if not all(path_ok(x) for x in paths):raise ValueError("relative byte path")
    return paths

def review(plan,raw):
    want=Counter(expected(plan));got=Counter(parse(raw))
    def rows(c):return [{"hex":k.hex(),"count":v} for k,v in sorted(c.items())]
    missing=want-got;unexpected=got-want
    return {"matched":not missing and not unexpected,"missing":rows(missing),
            "unexpected":rows(unexpected),"duplicates":rows(Counter({k:v for k,v in got.items() if v>1})),
            "approved_count":sum(want.values()),"delivered_count":sum(got.values())}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("result",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        result=review(json.loads(raw,object_pairs_hook=unique),read(a.result))
    except (OSError,ValueError,TypeError,RecursionError,OverflowError):
        print('{"status":"unavailable"}');return 2
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])

if __name__=="__main__":raise SystemExit(main())
