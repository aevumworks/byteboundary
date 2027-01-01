"""Actual local pytest CLI failure headings, Unicode-cell witness."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from wcwidth import wcswidth
from terminal_heading_receipt import receipt,width,fitted,SGR

TITLES=["test_abcd","test_订单状态","test_東京","test_한글","test_a測b"]

def replay():
    records=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d,"case_header.py");p.write_text("\n\n".join(f"def {t}():\n    assert False" for t in TITLES),encoding="utf-8")
        for columns in (60,80,120):
            for color in ("no","yes"):
                env=dict(os.environ,COLUMNS=str(columns),PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",PYTHONIOENCODING="utf-8")
                env.pop("PYTEST_ADDOPTS",None)
                cli=subprocess.run([sys.executable,"-B","-m","pytest","-p","no:cacheprovider","--color="+color,"--tb=short",str(p)],cwd=d,env=env,capture_output=True,encoding="utf-8")
                assert cli.returncode==1
                for title in TITLES:
                    lines=[line for line in cli.stdout.splitlines() if SGR.sub("",line).startswith("_") and f" {title} " in SGR.sub("",line)]
                    assert len(lines)==1,(title,lines)
                    r=receipt(lines[0],title,columns)
                    assert width(lines[0])==wcswidth(SGR.sub("",lines[0]))
                    fixed=fitted(title,columns);assert receipt(fixed,title,columns)["actual_columns"]==columns
                    records.append({"title":title,"columns":columns,"color":color,**r,"fitted_columns":width(fixed)})
    return records
if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True))
