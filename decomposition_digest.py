"""Compare raw and explicitly normalized UTF-8 digests with bounded streaming and finalization."""
import argparse
import codecs
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import unicodedata
from stream_decompose import DecompositionStream
from stream_compose import CompositionStream

MAX_INPUT=64*1024*1024
MAX_OUTPUT=256*1024*1024
MAX_CHUNK=1024*1024
MAX_CARRY=65_536


def receipt(chunks, *, form, max_input=MAX_INPUT, max_output=MAX_OUTPUT,
            max_nonstarters=None,max_retained_scalars=None):
    """Return nothing until the entire scalar input and normalization are finalized."""
    for value,limit in ((max_input,MAX_INPUT),(max_output,MAX_OUTPUT)):
        if type(value) is not int or not 0<=value<=limit:
            raise ValueError("invalid budget")
    decoder=codecs.getincrementaldecoder("utf-8")(errors="strict")
    if form in ("NFD","NFKD"):
        if max_retained_scalars is not None:
            raise ValueError("retained scalar budget is for NFC/NFKC only")
        budget=4096 if max_nonstarters is None else max_nonstarters
        if type(budget) is not int or not 0<=budget<=MAX_CARRY:
            raise ValueError("invalid nonstarter budget")
        normal=DecompositionStream(form,budget)
        carry_key="max_retained_nonstarters"
    elif form in ("NFC","NFKC"):
        if max_nonstarters is not None:
            raise ValueError("nonstarter budget is for NFD/NFKD only")
        budget=4096 if max_retained_scalars is None else max_retained_scalars
        if type(budget) is not int or not 1<=budget<=MAX_CARRY:
            raise ValueError("invalid retained scalar budget")
        normal=CompositionStream(form,budget)
        carry_key="max_retained_scalars"
    else:
        raise ValueError("unsupported normalization form")
    original,normalized=hashlib.sha256(),hashlib.sha256()
    in_bytes=out_bytes=0

    def update(text):
        nonlocal out_bytes
        payload=text.encode("utf-8")
        out_bytes+=len(payload)
        if out_bytes>max_output:raise ValueError("normalized byte budget exceeded")
        normalized.update(payload)

    for raw in chunks:
        if not isinstance(raw,bytes) or len(raw)>MAX_CHUNK:
            raise ValueError("expected bounded byte chunk")
        in_bytes+=len(raw)
        if in_bytes>max_input:raise ValueError("input byte budget exceeded")
        original.update(raw)
        update(normal.feed(decoder.decode(raw,final=False)))
    # This detects an incomplete final UTF-8 sequence before emitting any digest.
    update(normal.feed(decoder.decode(b"",final=True)))
    update(normal.finish())
    return {"raw_bytes":in_bytes,"raw_sha256":original.hexdigest(),
            "normalized_bytes":out_bytes,"normalized_sha256":normalized.hexdigest(),
            carry_key:normal.max_pending,"form":form,
            "unicode_database":unicodedata.unidata_version,"complete":True}


def file_receipt(path,chunk_bytes,**kwargs):
    if type(chunk_bytes) is not int or not 1<=chunk_bytes<=MAX_CHUNK:
        raise ValueError("invalid read chunk size")
    path=Path(path)
    if not path.is_file():raise ValueError("regular file required")
    def stamp(info):
        return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
    with path.open("rb") as stream:
        first=os.fstat(stream.fileno())
        if not stat.S_ISREG(first.st_mode):raise ValueError("regular file required")
        result=receipt(iter(lambda:stream.read(chunk_bytes),b""),**kwargs)
        if stamp(first)!=stamp(os.fstat(stream.fileno())) or first.st_size!=result["raw_bytes"]:
            raise ValueError("file changed while reading")
    return result


def compare(a,b):
    if (a["form"],a["unicode_database"])!=(b["form"],b["unicode_database"]):
        raise ValueError("normalization policies differ")
    return {"raw_digest_matches":(a["raw_bytes"],a["raw_sha256"])==(b["raw_bytes"],b["raw_sha256"]),
            "normalized_digest_matches":(a["normalized_bytes"],a["normalized_sha256"])==
                                        (b["normalized_bytes"],b["normalized_sha256"]),
            "reference":a,"delivery":b}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",type=Path);p.add_argument("delivery",type=Path)
    p.add_argument("--form",choices=("NFD","NFKD","NFC","NFKC"),required=True)
    p.add_argument("--chunk-bytes",type=int,default=65536)
    p.add_argument("--max-input",type=int,default=MAX_INPUT)
    p.add_argument("--max-output",type=int,default=MAX_OUTPUT)
    p.add_argument("--max-nonstarters",type=int,help="NFD/NFKD nonstarter carry limit (default 4096)")
    p.add_argument("--max-retained-scalars",type=int,help="NFC/NFKC decomposed scalar carry limit (default 4096)")
    a=p.parse_args(argv)
    try:
        options=dict(form=a.form,max_input=a.max_input,max_output=a.max_output,
                     max_nonstarters=a.max_nonstarters,max_retained_scalars=a.max_retained_scalars)
        result=compare(file_receipt(a.reference,a.chunk_bytes,**options),
                       file_receipt(a.delivery,a.chunk_bytes,**options))
    except (ValueError,OSError) as exc:
        # Never expose a partial digest or raw text on failure.
        print(f"review unavailable: {type(exc).__name__}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(not result["normalized_digest_matches"])


if __name__=="__main__":sys.exit(main())
