"""Actual Ruff config discovery contrasts in invented nested workspaces."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from ruff_scope_gate import run

def sha(raw):return hashlib.sha256(raw).hexdigest()
def trial(binary):
    rows=[]
    for app_limit,root_limit in ((20,100),(30,100),(20,40),(20,20)):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();app=root/"app";app.mkdir()
            contents={"ruff.toml":f'line-length = {root_limit}\nlint.select = ["E501"]\n',
                      "app/ruff.toml":f'line-length = {app_limit}\nlint.select = ["E501"]\n',
                      "app/main.py":"numbers = [1, 2, 3, 4, 5]\n",
                      "other.py":"x = 1\n"}
            for name,text in contents.items():(root/name).write_bytes(text.encode())
            plan={"files":[{"file":name,"config":cfg,"file_sha256":sha(contents[name].encode()),"config_sha256":sha(contents[cfg].encode())} for name,cfg in (("app/main.py","app/ruff.toml"),("other.py","ruff.toml"))]}
            expected=int(app_limit<25)
            for mode,cwd,args in (("single",app,["main.py"]),("mixed-app",app,["main.py","../other.py"]),
                                  ("mixed-other-first",app,["../other.py","main.py"]),("root",root,["app/main.py","other.py"])):
                r=subprocess.run([binary,"check","--no-cache","--output-format","json",*args],cwd=cwd,capture_output=True)
                assert r.returncode in (0,1)
                rows.append([app_limit,root_limit,mode,expected,r.returncode,len(json.loads(r.stdout))])
            result=run(root,plan,binary)
            assert result["clean"]==(expected==0)
            rows.append([app_limit,root_limit,"explicit-group",expected,int(not result["clean"]),sum(len(g["diagnostics"]) for g in result["groups"])])
    return {"ruff":subprocess.check_output([binary,"--version"]).decode().strip(),"rows":rows}
if __name__=="__main__":print(json.dumps(trial(str(Path(sys.argv[1]).resolve())),sort_keys=True,separators=(",",":")))
