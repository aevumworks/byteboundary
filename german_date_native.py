"""Native regex extraction plus dateparser, pinned Paperless v3.6.3 source."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import dateparser
import regex
from german_date_candidates import candidates

def replay(source):
    raw=Path(source).read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    assert blob=="07a9e24f0fdc27c2a8fccabf16f00c4283cf93e0"
    cls=next(x for x in ast.parse(raw).body if isinstance(x,ast.ClassDef))
    expr=next(x.value for x in cls.body if isinstance(x,ast.Assign) and x.targets[0].id=='DATE_REGEX')
    pattern=regex.compile(ast.literal_eval(expr.args[0]),regex.I)
    rows=[]
    months=['Jan','Feb','Mär','Apr','Mai','Jun','Jul','Aug','Sep','Okt','Nov','Dez']
    for i,name in enumerate(months,1):
      for dot in ['', '.']:
       for space in [' ', '\u00a0']:
        text=f'Rechnungsdatum: 15.{space}{name}{dot}{space}2026'
        expected=f'2026-{i:02d}-15'
        native=[]
        for m in pattern.finditer(text,timeout=0.1):
            parsed=dateparser.parse(m.group(),settings={'DATE_ORDER':'DMY','PREFER_DAY_OF_MONTH':'first','RETURN_AS_TIMEZONE_AWARE':True,'TIMEZONE':'Europe/Berlin'},locales=['de','en'])
            if parsed:native.append(parsed.date().isoformat())
        control=candidates(text)
        assert [x['iso_date'] for x in control]==[expected]
        assert text[control[0]['start']:control[0]['end']]==f'15.{space}{name}{dot}{space}2026'
        rows.append({'text':text,'native':native,'expected':expected,'control':control})
    return {'source_blob':blob,'dateparser':dateparser.__version__,'regex':regex.__version__,'observations':rows}

if __name__=='__main__': print(json.dumps(replay(sys.argv[1]),indent=2))
