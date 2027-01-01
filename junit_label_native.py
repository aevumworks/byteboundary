"""Actual pytest JUnit files, generated from invented label metadata."""
import json,os,subprocess,sys,tempfile,xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from junit_label_preflight import inspect,xml10
LABELS={"ascii":"worker1","cjk":"订单状态","punctuation":"A<&\"B","tab":"A\tB","esc":"A\x1bB","bel":"A\x07B","noncharacter":"A\ufffeB"}

def run(case):
    from tempfile import TemporaryDirectory
    field,family,label,s=case
    with TemporaryDirectory() as d:
        p=Path(d,"test_demo.py");p.write_text("def test_ok():\n    assert True\n")
        report=Path(d,"report.xml");env=dict(os.environ,PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",PYTHONIOENCODING="UTF-8")
        env.pop("PYTEST_ADDOPTS",None)
        cmd=[sys.executable,"-B","-m","pytest","-p","no:cacheprovider","-q",str(p),"--junitxml="+str(report),"-o","junit_family="+family]
        cmd+=(["-o","junit_suite_name="+s] if field=="suite" else ["--junitprefix="+s])
        completed=subprocess.run(cmd,cwd=d,env=env,capture_output=True,timeout=30)
        assert completed.returncode==0
        raw=report.read_bytes()
        try:
            root=ET.fromstring(raw);suite=root.find("testsuite");assert suite is not None
            actual=suite.get("name") if field=="suite" else suite.find("testcase").get("classname")
            match=actual==(s if field=="suite" else s+".test_demo")
            parsed=True
        except ET.ParseError:parsed=False;match=None
        approved=inspect([s])["valid_xml10_labels"]
        return {"field":field,"family":family,"label":label,"pytest_exit":completed.returncode,"xml10_label_valid":approved,"parsed":parsed,"literal_label_preserved":match}
def capture():
    values=dict(LABELS)
    for label,s in LABELS.items():
        if not inspect([s])["valid_xml10_labels"]:values["escaped_"+label]="".join(ch if xml10(ch) else f"#x{ord(ch):02X}" for ch in s)
    cases=[(f,x,k,v) for f,x in product(("suite","prefix"),("xunit1","xunit2")) for k,v in values.items()]
    with ThreadPoolExecutor(max_workers=4) as pool:return list(pool.map(run,cases))
if __name__=="__main__":print(json.dumps(capture(),indent=2,sort_keys=True))
