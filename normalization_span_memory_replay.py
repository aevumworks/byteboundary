"""Reproduce exact normalized search and compare retained prefix/suffix storage.

For entirely ASCII sources NFC/NFKC preserves bytes and code points;
even non-ASCII queries that normalize to ASCII can map hits directly.
Comparison with 3c0850f on Python 3.12: 1,024 ASCII "a" characters
and the NFKC query "ａａ" yield 1,023 overlapping identical source spans.
Twenty alternating runs gave median 4.27 ms vs 0.533 ms; traced peak
374,402 vs 134,754 bytes with inputs already allocated. Mixed Unicode
uses the original cut procedure (ligature control report and traced
peak unchanged). These are local bounded function measurements,
not general Unicode search throughput or total process memory.
"""
from collections import defaultdict
import json
import time
import tracemalloc
import unicodedata
from normalization_span_receipt import locate

def materialized(source,query,form):
    text=source.decode('utf8');norm=lambda value:unicodedata.normalize(form,value)
    needle=norm(query.decode('utf8'));whole=norm(text)
    offsets=[0]
    for ch in text:offsets.append(offsets[-1]+len(ch.encode('utf8')))
    prefix=[];suffix=[];starts=defaultdict(list)
    for i in range(len(text)+1):
        p,s=norm(text[:i]),norm(text[i:]);prefix.append(p);suffix.append(s)
        if p+s==whole:starts[len(p)].append(i)
    hits=unmapped=cursor=0;spans=[]
    while (k:=whole.find(needle,cursor))>=0:
        end=k+len(needle);hits+=1;cursor=k+1
        candidates=[[offsets[i],offsets[j]] for i in starts[k] for j in starts[end]
            if i<j and norm(text[i:j])==needle and prefix[i]+needle+suffix[j]==whole]
        if len(candidates)>1:raise ValueError('ambiguous original span')
        if candidates:spans.extend(candidates)
        else:unmapped+=1
    return dict(spans=spans,normalized_hits=hits,unmapped_hits=unmapped)

def run():
    rows=[]
    fixtures=[('absent','a'*1024,'Z','NFC'),('sparse','a'*511+'ﬃ'+'b'*512,'ffi','NFKC'),
        ('dense','a'*1024,'aa','NFC'),('reorder','a\u0315\u0300'*341,'à','NFC'),
        ('astral','🦤'*1023+'e','e','NFC')]
    for name,s,q,form in fixtures:
        results=[];reports=[]
        for mode,fn in [('materialized',materialized),('selected',locate)]:
            tracemalloc.start()
            try:
                start=time.perf_counter();data=fn(s.encode(),q.encode(),form)
                elapsed=time.perf_counter()-start;_,peak=tracemalloc.get_traced_memory()
            finally:tracemalloc.stop()
            reports.append({k:data[k] for k in ('spans','normalized_hits','unmapped_hits')})
            results.append(dict(mode=mode,seconds=elapsed,traced_peak_bytes=peak))
        assert reports[0]==reports[1]
        rows.append(dict(case=name,equal=True,hits=reports[0]['normalized_hits'],
            unmapped=reports[0]['unmapped_hits'],measurements=results))
    return rows
if __name__=='__main__':print(json.dumps(run(),indent=2))
