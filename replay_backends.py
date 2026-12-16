"""Measured diagnostic witnesses from two installed production backends."""
import argparse
import json
import platform
from subprocess import check_output

from byteboundary import scan

def python_check():
    return {
        "backend":platform.python_implementation(),
        "version":platform.python_version(),
        "cases":[
            {"hex":h,"audit":scan(bytes.fromhex(h),c,e)}
            for h in ("ef","efbb","efbbbf") for c in ("utf-8","utf-8-sig")
            for e in ("strict","replace")
        ],
    }

def jq_check(binary):
    version=check_output([binary,"--version"],text=True).strip()
    reports=[]
    for n in (4093,4094,4095,4096):
        sample=b"A"*n+"öZ".encode()
        out=check_output([binary,"-jRs","."],input=sample)
        reports.append(dict(prefix_bytes=n,expected_tail=sample[n:].hex(),
                            observed_tail=out[n:].hex(),preserved=out==sample))
    return dict(version=version,cases=reports)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jq",help="optional jq executable (not needed for core tool)")
    args=p.parse_args()
    out={"python":python_check()}
    if args.jq: out["jq"]=jq_check(args.jq)
    print(json.dumps(out,ensure_ascii=True,indent=2,sort_keys=True))
