"""Synthetic tokenizer startup: distinguish configuration import from encoder readiness."""
import hashlib
import json
import platform
from pathlib import Path
import statistics
from tempfile import TemporaryDirectory
import time

import tokenizers
from tokenizers import Tokenizer

QUERIES=("ab","abab","a b ab","b ab a","ba","aab","未知","")
EXPECTED=([3],[3,3],[1,2,3],[2,3,1],[2,1],[1,3],[0,0],[])

def legacy(n):
    vocab={"[UNK]":0,"a":1,"b":2,"ab":3}
    vocab.update({f"unused{i:06d}":i+4 for i in range(n-4)})
    return json.dumps(dict(version="1.0",truncation=None,padding=None,added_tokens=[],normalizer=None,
        pre_tokenizer={"type":"Whitespace"},post_processor=None,decoder=None,
        model=dict(type="BPE",dropout=None,unk_token="[UNK]",continuing_subword_prefix=None,
        end_of_word_suffix=None,fuse_unk=False,byte_fallback=False,ignore_merges=False,vocab=vocab,merges=[["a","b"]])),
        separators=(",",":"))

def run():
    rows=[]
    with TemporaryDirectory() as d:
        for n in (10000,100000):
            raw=legacy(n); p=Path(d)/"legacy.json";p.write_text(raw,encoding="utf8")
            config=Tokenizer.from_str(raw)
            canonical=config.to_str()
            q=Path(d)/"exported.json";q.write_text(canonical,encoding="utf8")
            del config
            methods=[("legacy-file",lambda:Tokenizer.from_file(str(p))),
                     ("legacy-read-string",lambda:Tokenizer.from_str(p.read_text(encoding="utf8"))),
                     ("exported-file",lambda:Tokenizer.from_file(str(q))),
                     ("exported-read-string",lambda:Tokenizer.from_str(q.read_text(encoding="utf8")))]
            samples={name:[] for name,_ in methods}
            for i in range(5):
                for name,load in (methods if i%2==0 else methods[::-1]):
                    t=time.perf_counter_ns();cfg=load();loaded=time.perf_counter_ns()
                    enc=cfg.compile() if hasattr(cfg,"compile") else cfg
                    ready=time.perf_counter_ns()
                    ids=tuple(enc.encode(text,add_special_tokens=False).ids for text in QUERIES)
                    assert ids==EXPECTED,(tokenizers.__version__,name,ids)
                    samples[name].append((loaded-t,ready-loaded,ready-t))
                    del enc,cfg
            for name,values in samples.items():
                rows.append(dict(vocab=n,mode=name,legacy_sha256=hashlib.sha256(raw.encode()).hexdigest(),
                    legacy_bytes=len(raw.encode()),exported_bytes=len(canonical.encode()),
                    exported_version=json.loads(canonical)["version"],
                    load_ns=statistics.median(v[0] for v in values),compile_ns=statistics.median(v[1] for v in values),
                    ready_ns=statistics.median(v[2] for v in values),samples_ns=values))
    return dict(tokenizers=tokenizers.__version__,python=platform.python_version(),machine=platform.machine(),
                system=platform.system(),queries=list(QUERIES),expected_ids=list(EXPECTED),rows=rows)
if __name__=="__main__":print(json.dumps(run(),indent=2,ensure_ascii=False))
