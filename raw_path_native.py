"""Actual fd on a synthetic POSIX byte roster; no real directory is read."""
import json,os,re,subprocess,sys,tempfile
from pathlib import Path
from raw_path_receipt import review

ROSTERS=[
    [b"plain.txt",b"with space.txt",b"with\nnewline.txt",b"-leading.txt"],
    [b"item-\xfe.txt",b"item-\xef\xbf\xbd.txt",b"item-\xff.txt",b"item-\x80.txt"],
    [b"dir-\xfe/a.txt",b"dir-\xef\xbf\xbd/a.txt",b"dir-\xff/b.txt"],
    [b"n-\xc3\xa9.txt",b"n-e\xcc\x81.txt",b"back\\slash.txt",b"mixed-\xfe\n.txt",b"mixed-\xef\xbf\xbd\n.txt"]
]

def run(binary):
    results=[]
    env={**os.environ,"LS_COLORS":"di=01;34:fi=00:*.txt=01;32","LC_ALL":"C.UTF-8"}
    for i,roster in enumerate(ROSTERS):
        plan={"relative_path_hex":[(b"./"+x).hex() for x in roster]}
        with tempfile.TemporaryDirectory() as d:
            for name in roster:
                path=os.fsencode(d)+b"/"+name
                os.makedirs(os.path.dirname(path),exist_ok=True)
                with open(path,"xb") as f:f.write(name)
            for mode,flags in (("raw",["--color=never"]),("format",["--color=never","--format","{}"]),("color",["--color=always"])):
                r=subprocess.run([binary,"-0","--threads","1","--type","f","--hidden","--no-ignore",*flags,"","."],cwd=d,env=env,capture_output=True,check=True)
                data=r.stdout
                if mode=="color":
                    # Diagnostic only: these controlled names contain no ESC.
                    # It is NOT safe to strip ANSI from arbitrary path names.
                    assert all(b"\x1b" not in x for x in roster)
                    data=re.sub(rb"\x1b\[[0-9;]*m",b"",data)
                paths=data[:-1].split(b"\0") if data else []
                receipt=review(plan,data)
                # Independently see whether each output exists in this invented root.
                exists=[os.path.isfile(os.fsencode(d)+b"/"+x) for x in paths]
                results.append({"roster":i,"mode":mode,"hex_paths":sorted(x.hex() for x in paths),
                                "existing_count":sum(exists),"receipt":receipt})
    return {"fd":subprocess.check_output([binary,"--version"]).decode().strip(),"records":results}

if __name__=="__main__":print(json.dumps(run(str(Path(sys.argv[1]).resolve())),sort_keys=True,separators=(",",":")))
