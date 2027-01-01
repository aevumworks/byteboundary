"""Local literal OCR-box substring search using a codepoint posting prefilter."""
import argparse
import json
from pathlib import Path
import sqlite3


def literal(value,limit,allow_empty=False):
    if type(value) is not str or len(value)>limit or (not value and not allow_empty) or "\0" in value:
        raise ValueError("bounded Unicode text required")
    value.encode("utf-8","strict")
    return value


def validate(rows):
    if type(rows) is not list or not 1<=len(rows)<=10000:raise ValueError("bounded OCR box roster")
    identities=set();total=0
    for row in rows:
        if type(row) is not dict or set(row)!={"asset","box","text"}:
            raise ValueError("explicit asset, box and text required")
        key=(literal(row["asset"],256),literal(row["box"],256))
        if key in identities:raise ValueError("duplicate box identity")
        identities.add(key);total+=len(literal(row["text"],4096,True))
        if total>200000:raise ValueError("total text budget")
    return rows


class BoxSearch:
    def __init__(self,rows):
        rows=validate(rows)
        self.db=sqlite3.connect(":memory:")
        self.db.executescript("""
        CREATE TABLE boxes(ord INTEGER PRIMARY KEY,asset TEXT NOT NULL,box TEXT NOT NULL,content TEXT NOT NULL);
        CREATE TABLE postings(ch TEXT NOT NULL,ord INTEGER NOT NULL,PRIMARY KEY(ch,ord)) WITHOUT ROWID;
        """)
        self.db.executemany("INSERT INTO boxes VALUES (?,?,?,?)",
                            ((i,r["asset"],r["box"],r["text"]) for i,r in enumerate(rows)))
        self.db.executemany("INSERT INTO postings VALUES (?,?)",
                            ((ch,i) for i,r in enumerate(rows) for ch in set(r["text"])))
    def close(self):self.db.close()
    def search(self,query):
        query=literal(query,128)
        counts=[(self.db.execute("SELECT count(*) FROM postings WHERE ch=?",(ch,)).fetchone()[0],ch)
                for ch in sorted(set(query))]
        size,ch=min(counts)
        if not size:return []
        # A rarest-character candidate is necessarily a superset; instr
        # enforces actual contiguous codepoints within one original box.
        rows=self.db.execute("""SELECT asset,box,instr(content,?)-1
          FROM postings JOIN boxes USING(ord) WHERE ch=? AND instr(content,?)>0
          ORDER BY ord""",(query,ch,query)).fetchall()
        return [{"asset":a,"box":b,"first_codepoint":i} for a,b,i in rows]


class AdaptiveBoxSearch(BoxSearch):
    """Immutable local index with cached counts and scan for dense matches.

    The branch is a heuristic for performance only. Both paths use
    the same literal predicate and the same original row order.
    """
    def __init__(self,rows):
        super().__init__(rows)
        self.db.execute("CREATE TABLE frequencies(ch TEXT PRIMARY KEY,n INTEGER NOT NULL) WITHOUT ROWID")
        self.db.execute("INSERT INTO frequencies SELECT ch,count(*) FROM postings GROUP BY ch")
        self.row_count=len(rows)
        self.db.commit()
        self.db.execute("PRAGMA query_only=ON")

    def search(self,query):
        query=literal(query,128)
        counts=[]
        for ch in sorted(set(query)):
            row=self.db.execute("SELECT n FROM frequencies WHERE ch=?",(ch,)).fetchone()
            if row is None:return []
            counts.append((row[0],ch))
        size,ch=min(counts)
        if size*2>=self.row_count:
            rows=self.db.execute("""SELECT asset,box,instr(content,?)-1
              FROM boxes WHERE instr(content,?)>0 ORDER BY ord""",(query,query))
        else:
            rows=self.db.execute("""SELECT asset,box,instr(content,?)-1
              FROM postings JOIN boxes USING(ord) WHERE ch=? AND instr(content,?)>0
              ORDER BY ord""",(query,ch,query))
        return [{"asset":a,"box":b,"first_codepoint":i} for a,b,i in rows]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("boxes",type=Path);p.add_argument("--query",action="append",required=True);a=p.parse_args()
    def unique(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError("duplicate JSON key")
            r[k]=v
        return r
    try:
        with a.boxes.open("rb") as f:raw=f.read(2*1024*1024+1)
        if len(raw)>2*1024*1024 or not 1<=len(a.query)<=128:raise ValueError("input budget")
        data=json.loads(raw,object_pairs_hook=unique)
        if type(data) is not dict or set(data)!={"boxes"}:raise ValueError("box roster required")
        index=AdaptiveBoxSearch(data["boxes"])
        try:reports=[{"query":q,"matches":index.search(q)} for q in a.query]
        finally:index.close()
    except (ValueError,TypeError,OSError,sqlite3.Error,RecursionError):p.exit(2,"OCR search unavailable\n")
    print(json.dumps({"reports":reports},sort_keys=True,ensure_ascii=True))
    return 0


if __name__=="__main__":raise SystemExit(main())
