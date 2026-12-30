"""Locate whole-scalar default Unicode casefold matches in original UTF-8 bytes."""
import argparse,hashlib,json,re
from pathlib import Path
import unicodedata

LIMIT=65536
MAX_MATCHES=4096

def locate(source,query):
    if not isinstance(source,bytes) or not isinstance(query,bytes) or len(source)>LIMIT or not 0<len(query)<=1024:
        raise ValueError("bounded UTF-8 source and nonempty query required")
    text=source.decode("utf-8","strict");needle=query.decode("utf-8","strict").casefold()
    if not needle:raise ValueError("empty folded query")
    pieces=[];boundary={0:0};pos=0;offset=0
    for c in text:
        part=c.casefold()
        if not part:raise ValueError("unsupported empty scalar fold")
        pieces.append(part);pos+=len(part);offset+=len(c.encode("utf-8"));boundary[pos]=offset
    folded="".join(pieces)
    if folded!=text.casefold():raise ValueError("unsupported contextual fold")
    cursor=0;spans=[];partial=0;hits=0
    while True:
        i=folded.find(needle,cursor)
        if i<0:break
        hits+=1
        if hits>MAX_MATCHES:raise ValueError("match budget")
        j=i+len(needle)
        if i in boundary and j in boundary:
            spans.append([boundary[i],boundary[j]])
        else:partial+=1
        cursor=i+1
    return {"source_sha256":hashlib.sha256(source).hexdigest(),"query_sha256":hashlib.sha256(query).hexdigest(),
            "unicode_version":unicodedata.unidata_version,"spans":spans,"partial_fold_hits":partial,"folded_hits":hits}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("query",type=Path);p.add_argument("--require-source-sha256",required=True);a=p.parse_args()
    try:
        with a.source.open("rb") as f:source=f.read(LIMIT+1)
        with a.query.open("rb") as f:query=f.read(1025)
        if not re.fullmatch(r"[a-f0-9]{64}",a.require_source_sha256) or hashlib.sha256(source).hexdigest()!=a.require_source_sha256:raise ValueError("source pin mismatch")
        r=locate(source,query)
    except (OSError,ValueError,UnicodeError):p.exit(2,"casefold span evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
