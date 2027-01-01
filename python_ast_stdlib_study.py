"""Non-executing study of explicitly selected standard-library module sources."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import sysconfig
from python_ast_receipt import compare,parse

# Explicit finite roster: common pure-Python utility modules, no user files,
# no interpreter/site configuration, no subprocess/multiprocessing machinery.
MODULES = ("argparse", "base64", "bisect", "calendar", "codecs", "collections/__init__",
           "contextlib", "copy", "csv", "dataclasses", "difflib", "enum", "fnmatch",
           "fractions", "functools", "hashlib", "heapq", "html/__init__", "inspect",
           "json/__init__", "json/decoder", "json/encoder", "math", "numbers",
           "operator", "pathlib", "pprint", "random", "re/__init__", "statistics",
           "string", "textwrap", "timeit", "typing", "uuid", "warnings")

def replay():
    root=Path(sysconfig.get_path('stdlib'))
    observations=[]
    for name in MODULES:
        path=root/(name+'.py')
        if not path.is_file():
            # Recent CPython moved pathlib to a package.
            path=root/name/'__init__.py'
        if not path.is_file():
            observations.append({'module':name,'status':'unavailable'});continue
        source=path.read_bytes()
        if len(source)>1_000_000:
            observations.append({'module':name,'status':'outside_budget'});continue
        try:
            a=parse(source);out=ast.unparse(a);b=ast.parse(out,type_comments=True);result=compare(a,b)
        except (SyntaxError,ValueError,RecursionError) as e:
            observations.append({'module':name,'status':'parse_or_roundtrip_error','exception':type(e).__name__});continue
        # Verify full structural traversal against independently serialized AST.
        assert result['matches']==(ast.dump(a)==ast.dump(b))
        observations.append({'module':name,'source_sha256':hashlib.sha256(source).hexdigest(),
                             'source_bytes':len(source),'nodes':sum(1 for _ in ast.walk(a)),
                             'status':'match' if result['matches'] else 'mismatch',
                             'mismatch_count':result['mismatch_count'],
                             'first_differences':result['first_differences']})
    return {'python':sys.version.split()[0],'observations':observations}

if __name__=='__main__':print(json.dumps(replay(),indent=2))
