"""Review expanded QName-valued attributes by element position (UTF-8 XML only)."""
import argparse
import json
from pathlib import Path
import re
from xml.parsers import expat

XSI="http://www.w3.org/2001/XMLSchema-instance"
SEP="\x1f"
QNAME=re.compile(r"(?:(?P<prefix>[A-Za-z_][A-Za-z0-9_.-]*):)?(?P<local>[A-Za-z_][A-Za-z0-9_.-]*)\Z")
MAX_BYTES=1024*1024
MAX_ELEMENTS=10000
MAX_DEPTH=64

def inventory(data, attribute=XSI+SEP+"type"):
    if not isinstance(data,bytes) or not 0<len(data)<=MAX_BYTES:
        raise ValueError("expected bounded UTF-8 XML")
    data.decode("utf-8","strict")
    parser=expat.ParserCreate(encoding="UTF-8",namespace_separator=SEP)
    scopes=[{"xml":"http://www.w3.org/XML/1998/namespace"}]
    pending={}
    structure=[]
    values={}
    def refuse(*_):
        raise ValueError("DTD/entities outside scope")
    def declaration(version,encoding,standalone):
        if version!="1.0" or (encoding and encoding.lower() not in ("utf-8","utf8")):
            raise ValueError("only XML 1.0 UTF-8 supported")
    def namespace(prefix,uri):
        pending[prefix or ""]=uri or ""
    def start(name,attrs):
        if len(structure)>=MAX_ELEMENTS or len(scopes)>MAX_DEPTH:
            raise ValueError("element or depth limit")
        env=scopes[-1].copy();env.update(pending);pending.clear();scopes.append(env)
        index=len(structure)+1
        structure.append((len(scopes)-1,name))
        if attribute in attrs:
            match=QNAME.fullmatch(attrs[attribute].strip(" \t\r\n"))
            if not match:
                values[index]=("unsupported_lexical",None)
            else:
                prefix=match.group("prefix")
                if prefix and not env.get(prefix):
                    values[index]=("unbound_prefix",None)
                else:
                    values[index]=("resolved",(env.get(prefix or "",""),match.group("local")))
    def end(_):
        scopes.pop()
    parser.XmlDeclHandler=declaration
    parser.StartNamespaceDeclHandler=namespace
    parser.StartElementHandler=start
    parser.EndElementHandler=end
    parser.StartDoctypeDeclHandler=refuse
    parser.EntityDeclHandler=refuse
    parser.ExternalEntityRefHandler=refuse
    parser.Parse(data,True)
    return structure,values

def compare(reference,delivery,attribute=XSI+SEP+"type"):
    a,x=inventory(reference,attribute)
    b,y=inventory(delivery,attribute)
    if not x or any(status!="resolved" for status,_ in x.values()):
        raise ValueError("reference has no fully resolved selected attributes")
    structure_matches=a==b
    rows=[]
    for i in sorted(set(x)|set(y)):
        if i not in x:
            status="added"
        elif i not in y:
            status="missing"
        elif y[i][0]!="resolved":
            status=y[i][0]
        else:
            status="same" if x[i]==y[i] else "changed"
        rows.append({"element_index":i,"status":status})
    # Ordinals are aligned only when the expanded element structure is equal.
    return {"scope":"selected_qname_attribute_expanded_identity_and_element_preorder",
            "matches":structure_matches and all(r["status"]=="same" for r in rows),
            "element_structure_matches":structure_matches,"reference_elements":len(a),
            "delivery_elements":len(b),"reference_selected":len(x),"delivery_selected":len(y),
            "rows":rows if structure_matches else [],
            "row_comparison_available":structure_matches}

def bounded(path):
    with path.open("rb") as file:data=file.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise ValueError("byte limit")
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",type=Path);p.add_argument("delivery",type=Path)
    p.add_argument("--attribute",default="{"+XSI+"}type",help="explicitly QName-valued attribute {namespace}local")
    args=p.parse_args()
    m=re.fullmatch(r"\{([^{}\x1f]+)\}([A-Za-z_][A-Za-z0-9_.-]*)",args.attribute)
    if not m:p.error("expected expanded attribute name")
    try:
        r=compare(bounded(args.reference),bounded(args.delivery),m[1]+SEP+m[2])
    except (OSError,ValueError,expat.ExpatError):
        p.exit(2,"QName review unavailable\n")
    print(json.dumps(r,indent=2))
    return int(not r["matches"])

if __name__=="__main__":raise SystemExit(main())
