"""Use only invented local scripts to compare interpreter and Linux launch."""
import errno
from itertools import product
import json
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

from launcher_text_receipt import inspect


def replay():
    if platform.system()!="Linux" or not shutil.which("node") or not shutil.which("python3"):
        raise RuntimeError("native Linux Node/Python fixture required")
    cases=[]
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for runtime in ("node","python3"):
            # These fixtures contain only one fixed print statement.
            body=b'console.log("FIXTURE")' if runtime=="node" else b'print("FIXTURE")'
            for bom,crlf in product((False,True),repeat=2):
                ending=b"\r\n" if crlf else b"\n"
                raw=(b"\xef\xbb\xbf" if bom else b"")+b"#!/usr/bin/env "+runtime.encode()+ending+body+ending
                path=root/("fixture.js" if runtime=="node" else "fixture.py")
                path.write_bytes(raw);path.chmod(0o700)
                explicit=subprocess.run([runtime,str(path)],capture_output=True,timeout=10)
                try: direct=subprocess.run([str(path)],capture_output=True,timeout=10)
                except OSError as e:
                    if e.errno!=errno.ENOEXEC:raise
                    direct_status="exec_format_error"
                else:direct_status="printed" if direct.returncode==0 and direct.stdout==b"FIXTURE\n" else "failed"
                explicit_status="printed" if explicit.returncode==0 and explicit.stdout==b"FIXTURE\n" else "failed"
                receipt=inspect(raw,runtime)
                if receipt["matches"]!=(direct_status=="printed"):
                    raise RuntimeError("receipt and controlled native launch disagree")
                if path.read_bytes()!=raw:raise RuntimeError("fixture changed")
                cases.append({"runtime":runtime,"bom":bom,"crlf":crlf,
                              "explicit":explicit_status,"direct":direct_status,
                              "receipt_matches":receipt["matches"]})
    return {"cases":cases,"native_launches":2*len(cases),
            "direct_successes":sum(c["direct"]=="printed" for c in cases),
            "explicit_successes":sum(c["explicit"]=="printed" for c in cases)}


if __name__=="__main__":print(json.dumps(replay(),sort_keys=True,indent=2))
