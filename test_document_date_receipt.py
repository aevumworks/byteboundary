import hashlib
import tempfile
import subprocess
import sys
import json
import unittest
from pathlib import Path
from document_date_receipt import review

class DocumentDateReviewTests(unittest.TestCase):
    def setUp(self):
        self.raw='😀\r\nRechnungsdatum: 31. Okt. 2026\r\nLieferdatum: 30. Nov. 2026'.encode()
    def test_source_label_and_span(self):
        r=review(self.raw,'Rechnungsdatum','2026-11-30')
        self.assertEqual(r['status'],'mismatch')
        h=r['candidates'][0]
        self.assertEqual(self.raw.decode()[h['start']:h['end']],'31. Okt. 2026')
        self.assertEqual(r['source_sha256'],hashlib.sha256(self.raw).hexdigest())
    def test_no_fallback(self):
        self.assertEqual(review(self.raw,'Andere','2026-10-31')['status'],'unavailable')
        self.assertEqual(review(self.raw+b'\nRechnungsdatum: 31. Okt. 2026','Rechnungsdatum','2026-10-31')['status'],'ambiguous')
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'document.txt';f.write_bytes(self.raw)
            cmd=[sys.executable,'-S','-B',str(Path(__file__).with_name('document_date_receipt.py')),str(f),'--label','Rechnungsdatum','--observed-date']
            for observed,code in [('2026-10-31',0),('2026-11-30',1)]:
                p=subprocess.run(cmd+[observed],capture_output=True)
                self.assertEqual(p.returncode,code)
                self.assertEqual(json.loads(p.stdout)['observed_date'],observed)
            self.assertEqual(f.read_bytes(),self.raw)
