"""Read-only review: exact labelled source date vs delivered metadata date."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from german_date_candidates import candidates

def review(raw, label, observed):
    if type(raw) is not bytes or len(raw)>4_000_000: raise ValueError("bounded UTF-8 source required")
    if type(label) is not str or not 1<=len(label)<=128 or any(c in label for c in '\r\n:'):raise ValueError("explicit literal label required")
    if type(observed) is not str or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',observed) or date.fromisoformat(observed).isoformat()!=observed:raise ValueError("ISO date required")
    text=raw.decode('utf-8')
    # A label must begin a line, followed by a colon; review dates only
    # inside that same line. Never infer that another date is equivalent.
    line_pattern=re.compile(r'^[ \t\u00a0]*'+re.escape(label)+r'[ \t\u00a0]*:[^\r\n]*',re.M)
    hits=[]
    for line in line_pattern.finditer(text):
        for loc in candidates(line.group()):
            hits.append(dict(loc,start=loc['start']+line.start(),end=loc['end']+line.start()))
    # Even identical repeated dates are ambiguous: occurrence is not
    # assumed to be duplicated evidence from the same field.
    if not hits: status='unavailable'
    elif len(hits)!=1: status='ambiguous'
    elif hits[0]['status']!='valid_candidate':status='invalid'
    else:status='match' if hits[0]['iso_date']==observed else 'mismatch'
    return {'source_sha256':hashlib.sha256(raw).hexdigest(),'status':status,
            'observed_date':observed,'candidates':hits}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('text',type=Path);p.add_argument('--label',required=True);p.add_argument('--observed-date',required=True);a=p.parse_args()
    if a.text.stat().st_size>4_000_000:p.error('source exceeds byte budget')
    try: out=review(a.text.read_bytes(),a.label,a.observed_date)
    except (ValueError,OSError) as e:p.error(str(e))
    print(json.dumps(out));return 0 if out['status']=='match' else 1

if __name__=='__main__':raise SystemExit(main())
