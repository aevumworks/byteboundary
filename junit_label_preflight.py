"""Preflight intended JUnit XML 1.0 attribute labels, without running tests."""
import argparse
import json
from pathlib import Path

def xml10(ch):
    n=ord(ch)
    return n in (9,10,13) or 0x20<=n<=0xd7ff or 0xe000<=n<=0xfffd or 0x10000<=n<=0x10ffff

def inspect(labels):
    if type(labels) is not list or not 1<=len(labels)<=512 or any(type(s) is not str or not 1<=len(s)<=4096 for s in labels):
        raise ValueError("explicit bounded label roster")
    rows=[];safe=[]
    for i,s in enumerate(labels,1):
        invalid=[{"index":j,"codepoint":f"U+{ord(ch):04X}"} for j,ch in enumerate(s) if not xml10(ch)]
        candidate="".join(ch if xml10(ch) else f"#x{ord(ch):02X}" for ch in s)
        safe.append(candidate)
        rows.append({"index":i,"xml10_character_valid":not invalid,"invalid":invalid,"xml_whitespace_count":sum(ch in "\r\n\t" for ch in s)})
    # If a literal label already uses the escape notation, the suggested
    # replacement can collapse distinct identities. Report instead of guessing.
    groups={}
    for index,(original,proposed) in enumerate(zip(labels,safe),1):
        groups.setdefault(proposed,[]).append((index,original))
    collisions=[ [i for i,_ in group] for group in groups.values() if len(set(s for _,s in group))>1]
    return {"valid_xml10_labels":all(r["xml10_character_valid"] for r in rows),"rows":rows,
            "replacement_collision_indices":collisions,"safe_literal_replacement_available":not collisions}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("labels",type=Path);p.add_argument("--suggest",action="store_true");a=p.parse_args()
    try:
        with a.labels.open("rb") as f:raw=f.read(256*1024+1)
        if len(raw)>256*1024:raise ValueError("file budget")
        labels=json.loads(raw.decode("utf-8"));r=inspect(labels)
        if a.suggest and r["safe_literal_replacement_available"]:
            r["suggested_labels"]=["".join(ch if xml10(ch) else f"#x{ord(ch):02X}" for ch in s) for s in labels]
    except (ValueError,OSError,TypeError,UnicodeError):p.exit(2,"Label evidence unavailable\n")
    # Ensure even labels with surrogate codepoints are escaped in diagnostics.
    print(json.dumps(r,sort_keys=True));return int(not r["valid_xml10_labels"])
if __name__=="__main__":raise SystemExit(main())
