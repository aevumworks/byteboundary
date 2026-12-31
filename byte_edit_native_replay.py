"""Read-only acceptance of harmless local text edits using a pinned SDK module."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from byte_edit_receipt import check, digest

BLOB = "a1d7ab09594e14ea0e799b95eb727f46af258465"


def replay(module_path):
    raw=Path(module_path).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=BLOB:
        raise ValueError("unapproved SDK module")
    spec=importlib.util.spec_from_file_location("pinned_apply_diff",module_path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    cases=[]
    for eol in ("\n","\r\n"):
        for prefix in ("header","开头","café","🌱"):
            for count in range(4):
                source=(prefix+eol+"sample-row"+eol+"footer"+eol)
                insertion="new-row"+"\r"*count
                diff="@@\r\n-sample-row\r\n+"+insertion+"\r\n"
                src=source.encode()
                start=src.index(b"sample-row")
                edit={"start":start,"end":start+len(b"sample-row"),"replacement_hex":insertion.encode().hex()}
                plan={"source_sha256":digest(src),"edits":[edit]}
                candidate=module.apply_diff(source,diff).encode()
                actual=check(src,candidate,plan)
                # Independent ordinary slicing reference is only a test oracle;
                # the receipt itself never creates or writes an output file.
                expected=src[:start]+insertion.encode()+src[edit["end"]:]
                control=check(src,expected,plan)
                if not control["matches"] or actual["matches"]!=(candidate==expected):
                    raise AssertionError("receipt disagrees with exact bytes")
                cases.append({"source_eol":"LF" if eol=="\n" else "CRLF","prefix":prefix,
                              "trailing_cr":count,"matches":actual["matches"],"control":control["matches"]})
    return {"native_blob":BLOB,"cases":cases,"native_matches":sum(x["matches"] for x in cases),
            "controls_match":sum(x["control"] for x in cases)}


if __name__=="__main__":
    print(json.dumps(replay(sys.argv[1]),sort_keys=True))
