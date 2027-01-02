"""Actual Ruff stdin autofix on invented small Python source, no file edits."""
import json,subprocess,sys
from pathlib import Path
from noqa_dormant_receipt import review
SOURCES={
 "dormant_import":'# import os  # noqa: F401\n',
 "dormant_except":'# try:\n#     int("1")\n# except Exception:  # noqa: BLE001\n#     pass\n',
 "indented":'if True:\n    # import os  # noqa: F401\n    pass\n',
 "mixed_dormant":'# import os  # noqa: F401, BLE001\n',
 "active_import":'import os  # noqa: F401\n',
 "active_except":'try:\n    int("1")\nexcept Exception:  # noqa: BLE001\n    pass\n',
 "string":'text = "# import os  # noqa: F401"\n',
 "plain":'# Nothing to suppress\n'
}
def run(binary):
    records=[]
    for kind,s in SOURCES.items():
        for mode,select in (("cleanup","F401,BLE001,RUF100"),("without_cleanup","F401,BLE001")):
            r=subprocess.run([binary,"check","--isolated","--no-cache","--select",select,"--fix","--stdin-filename","sample.py","-"],input=s.encode(),capture_output=True)
            assert r.returncode in (0,1)
            records.append({"case":kind,"mode":mode,"exit":r.returncode,"source":s,"candidate":r.stdout.decode(),
                            "receipt":review(s.encode(),r.stdout,["F401","BLE001"])})
    return {"ruff":subprocess.check_output([binary,"--version"]).decode().strip(),"records":records}
if __name__=="__main__":print(json.dumps(run(str(Path(sys.argv[1]).resolve())),sort_keys=True,separators=(",",":")))
