import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from literal_count_receipt import exact_counts, receipt


class LiteralCountTests(unittest.TestCase):
    def test_units_and_identity(self):
        src = {"unit": "codepoint", "pattern": "", "rows": [
            {"id": "A", "text": "e\u0301"}, {"id": "B", "text": "🙂"}, {"id": "C", "text": None}]}
        self.assertEqual(exact_counts(src), {"A": 3, "B": 2, "C": None})
        self.assertEqual(exact_counts(dict(src, unit="utf8-byte")), {"A":4, "B":5, "C":None})
        obs = [{"id": "B", "count": 3}, {"id":"A", "count": 2}, {"id":"C","count":None}]
        self.assertEqual(receipt(src, obs)["wrong_counts"], 2)
        self.assertEqual(receipt(src, obs[:2])["missing"], 1)
        with self.assertRaises(ValueError):
            receipt(src, obs + [obs[0]])
        with self.assertRaises(ValueError):
            receipt(src, [{"id":"A","count":True}])
        self.assertEqual(exact_counts(dict(src, pattern="é")), {"A":0,"B":0,"C":None})

    def test_cli_pinned_source(self):
        src = {"unit": "codepoint", "pattern": "", "rows": [{"id":"x","text":"鹈"}]}
        with tempfile.TemporaryDirectory() as d:
            src_path, out_path = Path(d)/"源.json", Path(d)/"result.json"
            src_path.write_text(json.dumps(src), encoding="utf-8")
            out_path.write_text(json.dumps([{"id":"x","count":4}]), encoding="utf-8")
            pin = hashlib.sha256(src_path.read_bytes()).hexdigest()
            cmd = [sys.executable, str(Path(__file__).with_name("literal_count_receipt.py")), str(src_path), str(out_path), "--source-sha256"]
            r = subprocess.run(cmd+[pin], capture_output=True)
            self.assertEqual(r.returncode, 1)
            self.assertEqual(json.loads(r.stdout)["wrong_counts"], 1)
            out_path.write_text('[{"id":"x","count":2}]')
            self.assertEqual(subprocess.run(cmd+[pin], capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(cmd+["0"*64], capture_output=True).returncode, 2)
