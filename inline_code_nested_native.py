"""Native replay of the opt-in selective LaTeX workaround."""
import argparse
import json
from pathlib import Path
import subprocess
from inline_code_spacing import fixture, read_pdf

ROOT=Path(__file__).resolve().parent


def replay(pandoc):
    filter_args=["--lua-filter",str(ROOT/"inline_code_nested_latex.lua")]
    source=fixture()
    def run(text,fmt,filtered):
        return subprocess.run([pandoc,"-f","markdown","-t",fmt]+(filter_args if filtered else []),
                              input=text,text=True,capture_output=True,check=True).stdout
    generated=run(source,"latex",True)
    original=run(source,"latex",False)
    lines=[line for line in generated.splitlines() if line]
    originals=[line for line in original.splitlines() if line]
    if len(lines)!=16 or len(originals)!=16:raise ValueError("fixture rendering roster")
    if lines[:4]!=originals[:4] or lines[12:]!=originals[12:]:
        raise ValueError("unaffected code changed")
    if any("\\VERB" in line or "\\texttt{" not in line for line in lines[4:12]):
        raise ValueError("nested code still highlighted")
    scope="`A    B`{.python}\n\n**`A    B`{.python}**\n\n```python\nprint(1)\n```\n"
    if run(scope,"latex",True)!=run(scope,"latex",False):
        raise ValueError("non-target LaTeX code changed")
    if run(source+scope,"html",True)!=run(source+scope,"html",False):
        raise ValueError("non-LaTeX output changed")
    return {"bare_unchanged":4,"nested_unhighlighted":8,"plain_unchanged":4,
            "strong_and_block_unchanged":True,"html_unchanged":True}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pandoc",default="pandoc")
    p.add_argument("--pdf",required=True)
    args=p.parse_args()
    receipt={"scope":replay(args.pandoc),"pdf":read_pdf(args.pdf)}
    print(json.dumps(receipt,sort_keys=True))
    raise SystemExit(int(not receipt["pdf"]["matched"]))
