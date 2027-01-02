"""Run read-only Ruff checks grouped by independently approved config and source bytes."""
import argparse,hashlib,json,subprocess,tomllib,re
from pathlib import Path
from literal_filename_receipt import unique

def checked(root,name,digest,suffix):
    if type(name) is not str or not name or ":" in name or "\\" in name or "\0" in name or any(p in ("",".","..") for p in name.split("/")):
        raise ValueError("relative path required")
    p=root/name
    if p.resolve()!=p or not p.is_file() or p.suffix!=suffix or p.stat().st_size>1024*1024:
        raise ValueError("ordinary bounded file required")
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("approved input pin")
    return p,raw

def validate_config(raw):
    config=tomllib.loads(raw.decode("utf-8"))
    # No extend, exclude, ignore, plugin, path-dependent or fix options in this profile.
    if not set(config)<= {"line-length","lint"} or type(config.get("line-length")) is not int or not 1<=config["line-length"]<=1000:
        raise ValueError("restricted explicit line-length and rules")
    lint=config.get("lint")
    if type(lint) is not dict or set(lint)!={"select"} or type(lint["select"]) is not list or not 1<=len(lint["select"])<=64 or any(type(x) is not str or not re.fullmatch(r"[A-Z]{1,10}[0-9]{0,5}",x) for x in lint["select"]):
        raise ValueError("explicit rule select required")

def run(root,plan,binary):
    root=Path(root).resolve()
    if type(plan) is not dict or set(plan)!={"files"} or type(plan["files"]) is not list or not 1<=len(plan["files"])<=512:
        raise ValueError("bounded approved file bindings")
    groups={};approved={}
    for row in plan["files"]:
        if type(row) is not dict or set(row)!={"file","file_sha256","config","config_sha256"}:
            raise ValueError("explicit file and config pins")
        source,sraw=checked(root,row["file"],row["file_sha256"],".py")
        conf,craw=checked(root,row["config"],row["config_sha256"],".toml")
        validate_config(craw)
        if source in approved:raise ValueError("duplicate file")
        approved[source]=(sraw,conf,craw);groups.setdefault(conf,[]).append(source)
    results=[]
    for conf,files in sorted(groups.items()):
        r=subprocess.run([str(Path(binary).resolve()),"check","--no-cache","--config",str(conf),"--output-format","json",*[str(p) for p in files]],cwd=root,capture_output=True,timeout=30)
        if r.returncode not in (0,1):raise ValueError("Ruff unavailable")
        diagnostics=json.loads(r.stdout,object_pairs_hook=unique)
        if type(diagnostics) is not list or (r.returncode==0)!= (not diagnostics):raise ValueError("Ruff exit/result mismatch")
        issues=[]
        for d in diagnostics:
            if type(d) is not dict or type(d.get("filename")) is not str or type(d.get("code")) is not str:raise ValueError("diagnostic shape")
            path=Path(d["filename"]).resolve()
            if path not in files:raise ValueError("diagnostic outside approved group")
            loc=d.get("location")
            if type(loc) is not dict or type(loc.get("row")) is not int or type(loc.get("column")) is not int:raise ValueError("location")
            issues.append({"file":path.relative_to(root).as_posix(),"code":d["code"],"row":loc["row"],"column":loc["column"]})
        results.append({"config":conf.relative_to(root).as_posix(),"files":[p.relative_to(root).as_posix() for p in files],"diagnostics":issues,"exit":r.returncode})
    for p,(raw,cfg,craw) in approved.items():
        if p.read_bytes()!=raw or cfg.read_bytes()!=craw:raise ValueError("input changed during lint")
    return {"clean":all(x["exit"]==0 for x in results),"groups":results}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path);p.add_argument("plan",type=Path);p.add_argument("--plan-sha256",required=True);p.add_argument("--ruff",required=True);a=p.parse_args()
    try:
        raw=a.plan.read_bytes()
        if len(raw)>1024*1024 or hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        out=run(a.root,json.loads(raw,object_pairs_hook=unique),a.ruff)
    except (OSError,ValueError,TypeError,subprocess.TimeoutExpired,RecursionError,OverflowError):
        print('{"status":"unavailable"}');return 2
    print(json.dumps(out,sort_keys=True));return int(not out["clean"])
if __name__=="__main__":raise SystemExit(main())
