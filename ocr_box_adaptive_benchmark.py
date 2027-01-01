"""Compare dense and selective literal searches, using the same invented boxes."""
import json
import random
import statistics
import time
from ocr_box_search import BoxSearch,AdaptiveBoxSearch

def corpus():
    sizes=[1,10,100,500,1000,2500,5000,7500,10000]
    chars="甲乙丙丁戊己庚辛壬"
    rows=[{"asset":str(i//3),"box":str(i),"text":"".join(ch for ch,n in zip(chars,sizes) if i<n)+" 资料 "+str(i)}
          for i in range(10000)]
    return rows,list(chars)+["无法","甲壬","己戊","己庚"]

def oracle(rows,q):
    return [{"asset":r["asset"],"box":r["box"],"first_codepoint":r["text"].find(q)} for r in rows if q in r["text"]]

def main():
    rows,queries=corpus()
    indexes={};build={}
    try:
        for name,cls in (("baseline",BoxSearch),("adaptive",AdaptiveBoxSearch)):
            start=time.perf_counter();indexes[name]=cls(rows);build[name]=round((time.perf_counter()-start)*1000,3)
        results=[];rng=random.Random(735)
        for q in queries:
            expected=oracle(rows,q)
            times={name:[] for name in indexes}
            for _ in range(15):
                order=list(indexes);rng.shuffle(order)
                for name in order:
                    start=time.perf_counter();actual=indexes[name].search(q)
                    times[name].append((time.perf_counter()-start)*1000)
                    assert actual==expected
            results.append({"query":q,"hits":len(expected),"median_ms":{n:round(statistics.median(t),6) for n,t in times.items()}})
        return {"boxes":len(rows),"build_ms":build,"query_results":results}
    finally:
        for x in indexes.values():x.close()
if __name__=="__main__":print(json.dumps(main(),ensure_ascii=True,sort_keys=True,indent=2))
