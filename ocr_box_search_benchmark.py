"""Bounded local SQLite benchmark; exact same rows and offsets."""
import json,time,statistics
from ocr_box_search import BoxSearch

def main():
    rows=[{"asset":str(i//2),"box":str(i),"text":"卡 资料 "+str(i)+( " 黄昏" if i%100==0 else "")}
          for i in range(10000)]
    start=time.perf_counter();index=BoxSearch(rows);build=time.perf_counter()-start
    out=[]
    try:
        for q in ("黄昏","卡","不存在"):
            timings={"scan":[],"index":[]}
            def scan():
                return [{"asset":a,"box":b,"first_codepoint":p} for a,b,p in index.db.execute(
                    "SELECT asset,box,instr(content,?)-1 FROM boxes WHERE instr(content,?)>0 ORDER BY ord",(q,q))]
            assert scan()==index.search(q)
            for j in range(7):
                order=("scan","index") if j%2==0 else ("index","scan")
                values={}
                for name in order:
                    start=time.perf_counter();values[name]=scan() if name=="scan" else index.search(q)
                    timings[name].append(time.perf_counter()-start)
                assert values["scan"]==values["index"]
            out.append({"query":q,"hits":len(values["scan"]),"scan_median_seconds":statistics.median(timings["scan"]),
                        "index_median_seconds":statistics.median(timings["index"])})
        return {"rows":len(rows),"build_seconds":build,"postings":index.db.execute("SELECT count(*) FROM postings").fetchone()[0],"queries":out}
    finally:index.close()
if __name__=="__main__":print(json.dumps(main(),ensure_ascii=True,sort_keys=True,indent=2))
