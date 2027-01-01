"""Audit ISO date + numeric weekday records without silent calendar shifts."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re

PATTERN=re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}) ([0-6])",re.ASCII)


def parse(text, convention):
    if convention not in ("sunday-zero","monday-zero"):
        raise ValueError("declare the weekday convention")
    if type(text) is not str or (m:=PATTERN.fullmatch(text)) is None:
        raise ValueError("require YYYY-MM-DD and one weekday digit")
    d=date.fromisoformat(m.group(1))
    code=d.weekday() if convention=="monday-zero" else (d.weekday()+1)%7
    if int(m.group(2))!=code:
        raise ValueError("date/weekday contradict declared convention")
    return d.isoformat()


def review(plan, delivered):
    if not isinstance(plan,dict) or set(plan)!={"convention","records"}:
        raise ValueError("invalid approved plan")
    convention=plan["convention"]
    if convention not in ("sunday-zero","monday-zero"):
        raise ValueError("invalid weekday convention")
    records=plan["records"]
    if not isinstance(records,dict) or not records or len(records)>100_000:
        raise ValueError("require bounded nonempty source roster")
    if not isinstance(delivered,dict) or records.keys()!=delivered.keys():
        raise ValueError("delivered record roster mismatch")
    output={}
    for key,text in records.items():
        if type(key) is not str or not key:
            raise ValueError("nonempty record ID required")
        expected=parse(text,convention)
        candidate=delivered[key]
        output[key]=type(candidate) is str and candidate==expected
    return {"matched":all(output.values()),"records":len(output),
            "mismatch_ids":[k for k,v in output.items() if not v]}


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate record or field")
        result[key]=value
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("delivered",type=Path)
    p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw=a.plan.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:
            raise ValueError("approved plan digest mismatch")
        plan=json.loads(raw,object_pairs_hook=unique)
        delivered=json.loads(a.delivered.read_bytes(),object_pairs_hook=unique)
        result=review(plan,delivered)
    except (ValueError,OSError,TypeError):
        p.exit(2,"invalid or unavailable date evidence\n")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["matched"] else 1


if __name__=="__main__":
    raise SystemExit(main())
