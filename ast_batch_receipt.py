"""Review explicit, independently pinned Python source pairs without execution."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import tempfile
from python_ast_receipt import receipt, MAX_BYTES

TOTAL_BYTES=16_000_000

def read_manifest(path):
    if path.stat().st_size>100_000:raise ValueError("manifest too large")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate JSON key")
            result[k]=v
        return result
    data=json.loads(path.read_text(encoding="utf8"),object_pairs_hook=unique)
    if type(data) is not list or not 1<=len(data)<=100:raise ValueError("1 to 100 explicit pairs required")
    ids=set();destinations=set()
    for row in data:
        if type(row) is not dict or set(row)!={"id","original","delivered","original_sha256"}:raise ValueError("explicit source pair and original hash required")
        i=row["id"]; pin=row["original_sha256"]
        if type(i) is not str or not i or len(i)>128 or i in ids:raise ValueError("unique pair id required")
        if type(pin) is not str or re.fullmatch("[a-f0-9]{64}",pin) is None:raise ValueError("original SHA-256 required")
        for field in ("original","delivered"):
            name=row[field]
            if type(name) is not str or not name or len(name)>250 or any(c in name for c in "\\:\0"):
                raise ValueError("explicit relative paths required")
            parts=name.split("/")
            if any(v in ("",".","..") for v in parts) or PurePosixPath(name).is_absolute():
                raise ValueError("relative child paths only")
        if row["original"]==row["delivered"] or row["delivered"] in destinations:raise ValueError("distinct delivered paths required")
        ids.add(i);destinations.add(row["delivered"])
    return data

def named_file(root,name):
    p=root
    for segment in name.split("/"):
        p=p/segment
        if p.is_symlink():raise ValueError("symlink outside this tool's scope")
    # File paths are trusted local input; this is not a hostile filesystem sandbox.
    if not p.is_file():raise FileNotFoundError(name)
    return p

def review_manifest(path):
    rows=read_manifest(path);root=path.parent.resolve();results=[];total=0
    for row in rows:
        item={"id":row["id"]};results.append(item)
        try:
            a=named_file(root,row["original"]);b=named_file(root,row["delivered"])
            sizes=a.stat().st_size+b.stat().st_size
            if max(a.stat().st_size,b.stat().st_size)>MAX_BYTES or total+sizes>TOTAL_BYTES:
                item["status"]="outside_budget";continue
            total+=sizes
            av,bv=a.read_bytes(),b.read_bytes()
            if len(av)>MAX_BYTES or len(bv)>MAX_BYTES or len(av)+len(bv)>sizes:
                item["status"]="outside_budget";continue
            if hashlib.sha256(av).hexdigest()!=row["original_sha256"]:
                item["status"]="original_changed";continue
            result=receipt(av,bv)
            item.update(result,status="match" if result["matches"] else "structural_difference")
        except FileNotFoundError:item["status"]="missing_file"
        except (ValueError,SyntaxError,RecursionError,OSError) as exc:
            item.update(status="unavailable",error_type=type(exc).__name__)
    return {"all_match":all(r["status"]=="match" for r in results),"pairs":results}

def demo():
    with tempfile.TemporaryDirectory() as d:
        base=Path(d);a=b"with ((a,b)): pass\n";b=b"with (a,b): pass\n"
        (base/'original.py').write_bytes(a);(base/'same.py').write_bytes(a);(base/'different.py').write_bytes(b)
        plan=[dict(id=i,original='original.py',delivered=f,original_sha256=hashlib.sha256(a).hexdigest()) for i,f in [('same','same.py'),('changed','different.py'),('missing','absent.py')]]
        path=base/'plan.json';path.write_text(json.dumps(plan),encoding='utf8')
        return review_manifest(path)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path,nargs='?');p.add_argument('--demo',action='store_true');a=p.parse_args()
    if bool(a.manifest)==a.demo:p.error("one manifest or --demo required")
    try:result=demo() if a.demo else review_manifest(a.manifest)
    except (ValueError,OSError) as exc:p.error(str(exc))
    print(json.dumps(result,ensure_ascii=True,indent=2));return 0 if result['all_match'] else 1

if __name__=='__main__':raise SystemExit(main())
