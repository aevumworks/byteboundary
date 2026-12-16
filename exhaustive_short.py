"""Exhaustively compare finalized decoding on every byte string of length <=2."""
import codecs
from itertools import product
import json
import platform

def observe(decode):
    try:
        return True,decode()
    except UnicodeDecodeError:
        return False,None

def check():
    records=[]
    for codec,error in product(("utf-8","utf-8-sig"),("strict","replace")):
        constructor=codecs.getincrementaldecoder(codec)
        checked=0
        diff=[]
        for n in range(3):
            for values in product(range(256),repeat=n):
                data=bytes(values)
                whole=observe(lambda:data.decode(codec,error))
                chunks=[(data,)] if n<2 else [(data,),(data[:1],data[1:])]
                for parts in chunks:
                    checked+=1
                    def streamed():
                        d=constructor(error)
                        return "".join(d.decode(p,final=False) for p in parts)+d.decode(b"",final=True)
                    out=observe(streamed)
                    if out!=whole:
                        diff.append(dict(chunks=[p.hex() for p in parts],whole=whole,stream=out))
        records.append(dict(encoding=codec,errors=error,compared=checked,differences=diff))
    return dict(runtime=platform.python_implementation(),version=platform.python_version(),
                total=sum(r["compared"] for r in records),records=records)

if __name__=="__main__":
    print(json.dumps(check(),sort_keys=True,ensure_ascii=True,indent=2))
