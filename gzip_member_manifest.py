"""Compile ordered source-shard digests and verify a gzip member sequence."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from gzip_members_receipt import MAX_BYTES,MAX_MEMBERS,receipt

MAX_MANIFEST=256*1024
SHA=re.compile(r"[0-9a-f]{64}\Z")


def compile_manifest(paths):
    """Derive expectations from explicitly approved precompression shards, in order."""
    paths=list(paths)
    if not 1<=len(paths)<=MAX_MEMBERS:
        raise ValueError("source member budget")
    total=0;aggregate=hashlib.sha256();members=[]
    for path in paths:
        if not Path(path).is_file():raise ValueError("expected local source shard")
        length=0;digest=hashlib.sha256()
        with Path(path).open("rb") as f:
            while True:
                data=f.read(min(65536,MAX_BYTES-total+1))
                if not data:break
                length+=len(data);total+=len(data)
                if total>MAX_BYTES:raise ValueError("source byte budget")
                digest.update(data);aggregate.update(data)
        members.append({"decoded_bytes":length,"sha256":digest.hexdigest()})
    return {"version":1,"members":members,"decoded_sha256":aggregate.hexdigest()}


def validate(manifest):
    if (not isinstance(manifest,dict) or set(manifest)!={"version","members","decoded_sha256"}
            or type(manifest["version"])is not int or manifest["version"]!=1
            or not isinstance(manifest["decoded_sha256"],str) or not SHA.fullmatch(manifest["decoded_sha256"])
            or not isinstance(manifest["members"],list) or not 1<=len(manifest["members"])<=MAX_MEMBERS):
        raise ValueError("invalid manifest structure")
    total=0
    for m in manifest["members"]:
        if (not isinstance(m,dict) or set(m)!={"decoded_bytes","sha256"}
                or type(m["decoded_bytes"])is not int or not 0<=m["decoded_bytes"]<=MAX_BYTES
                or not isinstance(m["sha256"],str) or not SHA.fullmatch(m["sha256"])):
            raise ValueError("invalid manifest member")
        total+=m["decoded_bytes"]
        if total>MAX_BYTES:raise ValueError("manifest byte budget")
    return manifest


def compare(manifest,observed):
    manifest=validate(manifest)
    expected=manifest["members"]
    actual=observed["members"]
    differences=[]
    for i in range(max(len(expected),len(actual))):
        if i>=len(expected):fields=["extra"]
        elif i>=len(actual):fields=["missing"]
        else:fields=[k for k in ("decoded_bytes","sha256") if expected[i][k]!=actual[i][k]]
        if fields:differences.append({"member":i+1,"fields":fields})
    digest_matches=manifest["decoded_sha256"]==observed["sha256"]
    return {"matched":not differences and digest_matches,
            "expected_count":len(expected),"actual_count":len(actual),
            "count_matches":len(expected)==len(actual),"decoded_sha256_matches":digest_matches,
            "member_differences":differences}


def read_manifest(path):
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate manifest member")
            result[k]=v
        return result
    def reject(_):raise ValueError("nonfinite manifest token")
    with path.open("rb") as f:raw=f.read(MAX_MANIFEST+1)
    if len(raw)>MAX_MANIFEST:raise ValueError("manifest byte budget")
    return validate(json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    c=sub.add_parser("compile",help="derive manifest from ordered approved original shard files")
    c.add_argument("sources",nargs="+",type=Path)
    v=sub.add_parser("verify",help="compare a received gzip to an independently approved manifest")
    v.add_argument("manifest",type=Path);v.add_argument("gzip",type=Path)
    a=p.parse_args()
    try:
        if a.action=="compile":
            out=compile_manifest(a.sources);status=0
        else:
            m=read_manifest(a.manifest)
            if not a.gzip.is_file():raise ValueError("expected local gzip")
            with a.gzip.open("rb") as f:r=receipt(iter(lambda:f.read(65536),b""))
            out=compare(m,r);status=int(not out["matched"])
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"gzip member manifest evidence unavailable\n")
    print(json.dumps(out,indent=2,sort_keys=True))
    return status


if __name__=="__main__":raise SystemExit(main())
