"""Invented PDF field-date review with two real local text extractors."""
import io
import json
import subprocess
import tempfile
from pathlib import Path
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from document_date_receipt import review

def replay():
    scenes=[
      ("match",["Rechnungsdatum: 31. Okt. 2026","Faelligkeitsdatum: 30. Nov. 2026"],"2026-10-31"),
      ("mismatch",["Rechnungsdatum: 31. Okt. 2026","Faelligkeitsdatum: 30. Nov. 2026"],"2026-11-30"),
      ("unavailable",["Lieferdatum: 31. Okt. 2026"],"2026-10-31"),
      ("ambiguous",["Rechnungsdatum: 31. Okt. 2026","Rechnungsdatum: 30. Nov. 2026"],"2026-10-31"),
      ("invalid",["Rechnungsdatum: 29. Feb. 2025"],"2025-02-28"),
      ("ambiguous",["Rechnungsdatum: 31. Okt. 2026 und 30. Nov. 2026"],"2026-10-31"),
      ("match",["Rechnungsdatum: 15. März 2026","Betrag: 123.45"],"2026-03-15"),
      ("match",["Rechnungsdatum: 15.\u00a0Dez.\u00a02026"],"2026-12-15"),
      ("unavailable",["Andere Rechnungsdatum: 15. Dez. 2026"],"2026-12-15"),
    ]
    observations=[]
    with tempfile.TemporaryDirectory() as d:
      for i,(expected,lines,observed) in enumerate(scenes):
        path=Path(d)/f'{i}.pdf'
        c=canvas.Canvas(str(path),invariant=1)
        for j,line in enumerate(lines):c.drawString(60,740-j*22,line)
        c.save()
        before=path.read_bytes()
        data={'poppler':subprocess.check_output(['pdftotext',str(path),'-']),
              'pypdf':PdfReader(io.BytesIO(before)).pages[0].extract_text().encode('utf8')}
        for engine,raw in data.items():
            r=review(raw,'Rechnungsdatum',observed)
            assert r['status']==expected,(engine,i,raw,r)
            observations.append({'scene':i,'engine':engine,'status':r['status'],
                                 'candidate_dates':[x['iso_date'] for x in r['candidates']]})
        assert path.read_bytes()==before
    return observations

if __name__=='__main__':print(json.dumps(replay(),indent=2))
