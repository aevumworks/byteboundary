"""Native Python AST serialization controls; no supplied code is executed."""
import ast
import json
import sys
from python_ast_receipt import compare

def replay():
    contexts=[
      'a','a, b','(a,b)','((a,b))','((a,))','(())','((a,b),)',
      '((a,b)) as c','((a,)) as c','(a,b) as c','((a,b),) as c',
      '(a as x,b as y)','call(a,b)','(call(a,b))','(a, call(b))',
      '((a,b), c)','(((a,b)))','((a,b), (c,d))',
      '((a,b), (c,d)) as e','(call(a),)'
    ]
    rows=[]
    for kind in ('with','async with'):
      for context in contexts:
        source='async def fixture():\n    '+kind+' '+context+':\n        pass\n' if kind=='async with' else kind+' '+context+':\n    pass\n'
        a=ast.parse(source,type_comments=True)
        native=ast.unparse(a);b=ast.parse(native,type_comments=True)
        # Independently parsed original text is the structural control.
        result=compare(a,b)
        assert result['matches']==(ast.dump(a)==ast.dump(b))
        rows.append({'source':source,'native':native,'result':result})
    return {'python':f'{sys.version_info.major}.{sys.version_info.minor}','rows':rows}

if __name__=='__main__':print(json.dumps(replay(),indent=2))
