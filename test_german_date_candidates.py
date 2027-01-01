import tempfile
import unittest
import subprocess
import json
import sys
from pathlib import Path
from german_date_candidates import candidates

class GermanDateTests(unittest.TestCase):
    def test_exact_source_spans(self):
        text="😀 Datum:\r\n31. Okt. 2026;\r\n29. Feb. 2024"
        rows=candidates(text)
        self.assertEqual([text[r['start']:r['end']] for r in rows],['31. Okt. 2026','29. Feb. 2024'])
        self.assertEqual([r['iso_date'] for r in rows],['2026-10-31','2024-02-29'])
    def test_invalid_or_other(self):
        self.assertEqual(candidates('29. Feb. 2025')[0]['status'],'invalid_calendar_date')
        self.assertEqual(candidates('31. XYZ. 2026'),[])
        self.assertEqual(candidates('1231. Okt. 2026'),[])
    def test_ambiguity_preserved(self):
        self.assertEqual(len(candidates('15. Jan. 2026\n31. Dez. 2026')),2)
    def test_cli_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'doc.txt'; raw='😀\r\n31.\u00a0Okt.\u00a02026'.encode()
            f.write_bytes(raw)
            data=json.loads(subprocess.check_output([sys.executable,'-S','-B',str(Path(__file__).with_name('german_date_candidates.py')),str(f)]))
            self.assertEqual(data['candidates'][0]['start'],3)
            self.assertEqual(data['candidates'][0]['iso_date'],'2026-10-31')
            self.assertEqual(f.read_bytes(),raw)
