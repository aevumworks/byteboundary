"""Calibrate path selector behavior on an isolated synthetic checkout."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from literal_file_roster import review

TEXTS={"app.ts":"needle\n","src/a.ts":"needle\n","src/b.tsx":"needle\n",
       "src/ui/c.tsx":"needle\n","docs/语言 x.ts":"needle\n","docs/none.ts":"nothing\n"}
SELECTED={
    "*.ts":["app.ts","src/a.ts","docs/语言 x.ts","docs/none.ts"],
    "*.{ts,tsx}":list(TEXTS),
    "**/*.ts":["app.ts","src/a.ts","docs/语言 x.ts","docs/none.ts"],
    "src/**":["src/a.ts","src/b.tsx","src/ui/c.tsx"],
}


def replay():
    results=[]
    with TemporaryDirectory(prefix="literal roster ") as t:
        root=Path(t)
        for name,content in TEXTS.items():
            f=root/name;f.parent.mkdir(parents=True,exist_ok=True)
            f.write_text(content,encoding="utf8")
        subprocess.run(["git","init","-q"],cwd=t,check=True,timeout=10)
        subprocess.run(["git","add","-f","."],cwd=t,check=True,timeout=10)
        for pattern,selection in SELECTED.items():
            plan=dict(literal="needle",selected=selection,texts=TEXTS)
            for tool,args in [
                ("rg",["rg","--no-config","--no-ignore","-0","-l","-F","-g",pattern,"needle","."]),
                ("git",["git","grep","-z","-l","-F","needle","--",pattern]),
                ("grep",["grep","-Z","-rlF","--exclude-dir=.git","--include="+pattern,"needle","."])]:
                p=subprocess.run(args,cwd=t,capture_output=True,timeout=10)
                if p.returncode not in (0,1):raise RuntimeError(tool+" failed")
                names=[x.decode("utf8").removeprefix("./") for x in p.stdout.split(b"\0") if x]
                r=review(plan,names)
                results.append(dict(tool=tool,pattern=pattern,exit=p.returncode,**r))
    return dict(cases=results,matched=sum(r["matched"] for r in results))


if __name__=="__main__":print(json.dumps(replay(),indent=2,sort_keys=True,ensure_ascii=False))
