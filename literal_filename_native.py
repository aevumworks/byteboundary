"""Actual fd literal search output with Unicode titlecase filename controls."""
import hashlib,json,subprocess,sys,tempfile,unicodedata
from pathlib import Path
from literal_filename_receipt import review

def replay(binary):
    binary=str(Path(binary).resolve())
    version=subprocess.check_output([binary,"--version"],text=True).strip()
    letters=[chr(n) for n in range(0x110000) if unicodedata.category(chr(n))=="Lt"]
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for i,letter in enumerate(letters):
            case=root/str(i);case.mkdir()
            names=sorted({letter,letter.lower(),letter.upper()})
            paths=["./"+x+".txt" for x in names]
            for path in paths:(case/path[2:]).write_text("invented")
            plan={"literal":letter,"paths":paths}
            def native(flags):
                return subprocess.check_output([binary,"--color","never","--type","f","--print0","--fixed-strings",*flags,letter,"."],cwd=case)
            default=review(plan,native([]))
            strict=review(plan,native(["--case-sensitive"]))
            assert strict["matched"]
            records.append({"literal":letter,"default":default,"explicit_case":strict})
    return {"fd":version,"unicode":unicodedata.unidata_version,"cases":len(records),"default_mismatches":sum(not r["default"]["matched"] for r in records),"explicit_mismatches":sum(not r["explicit_case"]["matched"] for r in records),"records":records}
if __name__=="__main__":print(json.dumps(replay(sys.argv[1]),ensure_ascii=True,sort_keys=True,indent=2))
