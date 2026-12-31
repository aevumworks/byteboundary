"""Fresh native processes: do not assume one run is the collision policy."""
from collections import Counter
from pathlib import Path
import json
import subprocess
import sys

ROUNDS=12


def run():
    path=Path(__file__).with_name("tokenizer_added_identity_replay.py")
    trials=[]
    for _ in range(ROUNDS):
        data=json.loads(subprocess.check_output([sys.executable,"-B",str(path)],timeout=30))
        if len(data["rows"])!=24:raise ValueError("incomplete native matrix")
        if trials and data["tokenizers"]!=trials[0]["tokenizers"]:raise ValueError("runtime changed")
        for r in data["rows"]:
            if not r["declarations_match"] or not r["tail_match"]:
                raise ValueError("declaration or unaffected-ID mismatch")
            if r["flags"]!=[True,True] and not r["encoding_match"]:
                raise ValueError("different noncollision route")
            if r["flags"]==[True,True]:
                for phase in ("before","after"):
                    if r[phase][0] not in ([3],[4]) or r[phase][1]!=r[phase][0]:
                        raise ValueError("unexpected collision ID")
        trials.append(data)
    # Record only actual observed choice pairs and count distributions.
    pairs={}
    for trial in trials:
        for r in trial["rows"]:
            if r["flags"]==[True,True]:
                k=r["normalizer"]+":"+str(r["reversed"])
                d=pairs.setdefault(k,Counter())
                d[str(r["before"][0][0])+"->"+str(r["after"][0][0])]+=1
    return {"tokenizers":trials[0]["tokenizers"],"rounds":ROUNDS,"cases":24*ROUNDS,
            "declared_roster_matches":sum(t["summary"]["declaration_matches"] for t in trials),
            "unaffected_tail_matches":sum(t["summary"]["tail_matches"] for t in trials),
            "roundtrip_matches":sum(t["summary"]["encoding_matches"] for t in trials),
            "per_process_matches":[t["summary"]["encoding_matches"] for t in trials],
            "collision_pairs":{k:dict(v) for k,v in pairs.items()}}


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
