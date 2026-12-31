"""No-install CLI trial for exact query/ID capture, using synthetic records."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent.parent

def main():
    rows=[{"key":"normalized","text":"FOO","ids":[3,5]},
          {"key":"literal","text":"foo","ids":[4]},
          {"key":"empty","text":"","ids":[]}]
    variants={
        "exact":rows,
        "id_changed":[dict(rows[0],ids=[4,5]),*rows[1:]],
        "text_changed":[dict(rows[0],text="foo"),*rows[1:]],
        "reordered":list(reversed(rows)),
        "omitted":rows[:2],
        "duplicate":rows+[rows[0]],
        "wrong_pin":rows,
    }
    cases=[]
    with tempfile.TemporaryDirectory() as tmp:
        approved=Path(tmp)/"approved roster.json"
        observed=Path(tmp)/"observed roster.json"
        approved.write_bytes(json.dumps(rows).encode("utf-8"))
        pin=hashlib.sha256(approved.read_bytes()).hexdigest()
        for name,output in variants.items():
            observed.write_bytes(json.dumps(output).encode("utf-8"))
            before=observed.read_bytes()
            q=subprocess.run([sys.executable,"-E","-S","-B",str(ROOT/"token_id_roster_review.py"),
                              str(approved),str(observed),"--approved-sha256",
                              "0"*64 if name=="wrong_pin" else pin],
                             capture_output=True,check=False,timeout=10)
            receipt=json.loads(q.stdout)
            cases.append({"case":name,"exit":q.returncode,"status":receipt["status"],
                          "id_changes":receipt.get("ids_changed_positions"),
                          "text_changes":receipt.get("text_changed_positions"),
                          "order_changed":receipt.get("order_changed"),
                          "missing":receipt.get("missing_positions")})
            assert observed.read_bytes()==before and hashlib.sha256(approved.read_bytes()).hexdigest()==pin
    assert [r["exit"] for r in cases]==[0,1,1,1,1,2,2]
    return {"trial_ok":True,"native_tokenizers_executed":0,"files_unchanged":True,"cases":cases}

if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True))
