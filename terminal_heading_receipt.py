"""Measure a terminal heading in explicit columns for plain narrow/wide text."""
import argparse,json,re,unicodedata
from pathlib import Path
SGR=re.compile(r"\x1b\[[0-9;]{0,64}m")

def width(text):
    if type(text) is not str or len(text)>4096:raise ValueError("bounded heading text")
    n=0
    for ch in SGR.sub("",text):
        if 32<=ord(ch)<=126:n+=1;continue
        category=unicodedata.category(ch);east=unicodedata.east_asian_width(ch)
        if category[0] not in ("L","N") or east not in ("W","F","N","Na","H"):
            raise ValueError("unsupported ambiguous, control, symbol or combining character")
        n+=2 if east in ("W","F") else 1
    return n

def fitted(title,columns):
    if type(columns) is not int or not 1<=columns<=512 or not title or SGR.search(title):raise ValueError("plain title and column budget")
    remaining=columns-width(title)-2
    if remaining<2:raise ValueError("title cannot fit with separators")
    return "_"*(remaining//2)+" "+title+" "+"_"*(remaining-remaining//2)

def receipt(line,title,columns):
    if type(columns) is not int or not 1<=columns<=512 or not title:raise ValueError("explicit heading and width")
    plain=SGR.sub("",line)
    if not re.fullmatch(r"_+ "+re.escape(title)+r" _+",plain):raise ValueError("declared title/separator missing")
    columns_actual=width(line)
    return {"actual_columns":columns_actual,"limit":columns,"overflow":max(0,columns_actual-columns),"matched":columns_actual<=columns}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("heading",type=Path,nargs="?");p.add_argument("--fit",action="store_true");p.add_argument("--title",required=True);p.add_argument("--columns",required=True,type=int);a=p.parse_args()
    try:
        if a.fit:
            if a.heading is not None:raise ValueError("fit requires title only")
            print(fitted(a.title,a.columns));return 0
        if a.heading is None:raise ValueError("heading required")
        with a.heading.open("rb") as f:raw=f.read(32769)
        if len(raw)>32768:raise ValueError("file limit")
        r=receipt(raw.decode("utf-8").removesuffix("\n").removesuffix("\r"),a.title,a.columns)
    except (ValueError,OSError,UnicodeError):p.exit(2,"Heading evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
