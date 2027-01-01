"""Review ordered bounded text reads against a literal independent source."""
import argparse
import json
from pathlib import Path

def expected(source,calls):
    if type(source) is not str or len(source)>200_000 or type(calls) is not list or not 1<=len(calls)<=4096:
        raise ValueError("bounded explicit text source and call list required")
    cur=0;out=[]
    for step in calls:
        if type(step) is not dict or set(step)!={"operation","size"} or step["operation"] not in ("read","readline") or type(step["size"]) is not int or not -1<=step["size"]<=200_000:
            raise ValueError("explicit read/readline size required")
        end=len(source)
        if step["operation"]=="readline":
            line=source.find("\n",cur)
            if line!=-1:end=line+1
        if step["size"]>=0:end=min(end,cur+step["size"])
        out.append(source[cur:end]);cur=end
    return out

def review(source,calls,observed):
    want=expected(source,calls)
    if type(observed) is not list or len(observed)!=len(want) or any(type(x) is not str for x in observed):
        raise ValueError("one observed text value per call required")
    if sum(map(len,observed))>400_000:raise ValueError("observed codepoint budget")
    diffs=[{"call":i,"expected_codepoints":len(a),"observed_codepoints":len(b)}
           for i,(a,b) in enumerate(zip(want,observed)) if a!=b]
    return {"matches":not diffs,"calls":len(want),"mismatch_count":len(diffs),"first_differences":diffs[:30]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('trace',type=Path);a=p.parse_args()
    try:
        if a.source.stat().st_size>800_000 or a.trace.stat().st_size>4_000_000:raise ValueError("file budget")
        source=a.source.read_bytes().decode('utf8');t=json.loads(a.trace.read_text(encoding='utf8'))
        if type(t) is not dict or set(t)!={'calls','observed'}:raise ValueError("explicit calls and observations required")
        r=review(source,t['calls'],t['observed'])
    except (ValueError,OSError) as e:p.error(str(e))
    print(json.dumps(r));return 0 if r['matches'] else 1

if __name__=='__main__':raise SystemExit(main())
