"""Find explicit German calendar dates and retain original source spans."""
import argparse
from datetime import date
import json
from pathlib import Path
import re

MONTHS = {
    'jan':1,'januar':1,'feb':2,'februar':2,'mär':3,'märz':3,'mrz':3,
    'apr':4,'april':4,'mai':5,'jun':6,'juni':6,'jul':7,'juli':7,
    'aug':8,'august':8,'sep':9,'sept':9,'september':9,
    'okt':10,'oktober':10,'nov':11,'november':11,'dez':12,'dezember':12,
}
_PATTERN = re.compile(r"(?<![\w.])([0-9]{1,2})\.[ \t\u00a0]+([A-Za-zÄÖÜäöü]{3,9})\.?[ \t\u00a0]+([0-9]{4})(?!\w)", re.I)

def candidates(text):
    if type(text) is not str or len(text)>1_000_000:raise ValueError("bounded source text required")
    out=[]
    for match in _PATTERN.finditer(text):
        day,month,year=match.groups()
        number=MONTHS.get(month.casefold())
        if number is None:continue
        try: value=date(int(year),number,int(day)).isoformat()
        except ValueError:value=None
        out.append({"start":match.start(),"end":match.end(),"iso_date":value,
                    "status":"valid_candidate" if value else "invalid_calendar_date"})
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("text",type=Path)
    a=p.parse_args()
    if a.text.stat().st_size>4_000_000:p.error("source exceeds byte budget")
    # Preserve CRLF and other original Unicode character offsets.
    text=a.text.read_bytes().decode("utf-8")
    print(json.dumps({"candidates":candidates(text)},ensure_ascii=True))

if __name__=='__main__':main()
