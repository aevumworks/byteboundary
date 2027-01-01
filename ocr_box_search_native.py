"""Actual SQLite FTS and literal search over invented OCR boxes, no image or service."""
import json
import sqlite3
from ocr_box_search import BoxSearch

BOXES=[{"asset":a,"box":str(i),"text":t} for i,(a,t) in enumerate([
    ("a","卡详情"),("a","银行卡"),("b","卡"),("c","详情卡"),("d","卡卡详情"),
    ("e","卡"),("e","详情"),("f","银行卡详情"),("g","𝄞卡𠀀"),("h","截图 卡"),
    ("i","Cafe\u0301 卡"),("j","Café"),("k","카드"),("k","𠀀详情"),
    ("l","卡-详情"),("m",""),("n","a_b%卡"),("o","详情"),("p","卡详"),("q","卡 详情")])]
QUERIES=["卡","卡详","卡详情","详情","详情卡","卡卡","𠀀","卡𠀀","银行卡","截图","Café","Cafe\u0301","%","卡-详情","不存在"]

def oracle(q,rows=BOXES):
    return [{"asset":r["asset"],"box":r["box"],"first_codepoint":r["text"].find(q)}
            for r in rows if q in r["text"]]

def replay():
    index=BoxSearch(BOXES)
    db=sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE uni USING fts5(content, tokenize='unicode61')")
    db.execute("CREATE VIRTUAL TABLE tri USING fts5(content, tokenize='trigram case_sensitive 1')")
    for table in ("uni","tri"):
        db.executemany(f"INSERT INTO {table}(rowid,content) VALUES (?,?)",((i+1,b["text"]) for i,b in enumerate(BOXES)))
    result=[]
    for q in QUERIES:
        expected=oracle(q);actual=index.search(q);assert expected==actual
        def hits(table):
            phrase='"'+q.replace('"','""')+'"'
            return [BOXES[i-1]["box"] for i, in db.execute(f"SELECT rowid FROM {table} WHERE {table} MATCH ? ORDER BY rowid",(phrase,))]
        result.append({"query":q,"literal":actual,"unicode61_boxes":hits("uni"),"trigram_boxes":hits("tri")})
    index.close();db.close()
    return {"sqlite":sqlite3.sqlite_version,"boxes":BOXES,"queries":result}

if __name__=="__main__":print(json.dumps(replay(),ensure_ascii=True,sort_keys=True,indent=2))
