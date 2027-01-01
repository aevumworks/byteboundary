"""Read-only structural AST receipt for two explicit Python source texts."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

MAX_BYTES=1_000_000

def parse(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:raise ValueError("bounded Python source required")
    return ast.parse(raw.decode('utf-8-sig'),type_comments=True)

def compare(a,b,limit=20):
    differences=[];total=0;stack=[('root',a,b)]
    while stack:
        path,x,y=stack.pop()
        reason=None
        if type(x) is not type(y):reason='node_or_value_type'
        elif isinstance(x,ast.AST):
            for field in reversed(x._fields):
                stack.append((path+'.'+field,getattr(x,field),getattr(y,field)))
        elif isinstance(x,list):
            if len(x)!=len(y):reason='list_length'
            for i in range(min(len(x),len(y))-1,-1,-1):stack.append((f'{path}[{i}]',x[i],y[i]))
        elif x!=y:reason='value'
        if reason:
            total+=1
            if len(differences)<limit:differences.append({'path':path,'reason':reason,'original_type':type(x).__name__,'delivered_type':type(y).__name__})
    return {'matches':total==0,'mismatch_count':total,'first_differences':differences}

def receipt(original,delivered):
    a=parse(original);b=parse(delivered)
    return {'python':f'{sys.version_info.major}.{sys.version_info.minor}',
            'original_sha256':hashlib.sha256(original).hexdigest(),
            'delivered_sha256':hashlib.sha256(delivered).hexdigest(),**compare(a,b)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('original',type=Path);p.add_argument('delivered',type=Path);a=p.parse_args()
    try:
        for path in (a.original,a.delivered):
            if path.stat().st_size>MAX_BYTES:raise ValueError("source file exceeds byte budget")
        r=receipt(a.original.read_bytes(),a.delivered.read_bytes())
    except (ValueError,OSError,SyntaxError,RecursionError) as exc:p.error(str(exc))
    print(json.dumps(r));return 0 if r['matches'] else 1

if __name__=='__main__':raise SystemExit(main())
