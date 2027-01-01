import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from weekday_date_receipt import parse,review

HERE=Path(__file__).resolve().parent
EX=HERE/"examples/weekday-date"


class WeekdayDateTests(unittest.TestCase):
    def test_leap_and_boundaries(self):
        self.assertEqual(parse("2024-02-29 4","sunday-zero"),"2024-02-29")
        self.assertEqual(parse("2024-02-29 3","monday-zero"),"2024-02-29")
        self.assertEqual(parse("2024-12-31 2","sunday-zero"),"2024-12-31")
        self.assertEqual(parse("2025-01-01 2","monday-zero"),"2025-01-01")

    def test_reject(self):
        for text in ("2024-02-29 3","2025-02-29 6","2024-02-29 04","2024-02-29 ４","2024-02-29 4\n"):
            with self.assertRaises(ValueError):
                parse(text,"sunday-zero")
        with self.assertRaises(ValueError):
            parse("2024-02-29 4","guess")

    def test_roster(self):
        plan={"convention":"sunday-zero","records":{"row-A":"2024-02-29 4"}}
        with self.assertRaises(ValueError):
            review(plan,{"row-B":"2024-02-29"})
        self.assertFalse(review(plan,{"row-A":"2024-03-07"})["matched"])
        self.assertTrue(review(plan,{"row-A":"2024-02-29"})["matched"])

    def test_examples(self):
        digest="2ac864959d7b907df76e53b0438308c0e3246c1998436d28222dbc452294c1cb"
        self.assertEqual(hashlib.sha256((EX/"plan.json").read_bytes()).hexdigest(),digest)
        for name,code,failures in (("native",1,28),("control",0,0)):
            p=subprocess.run([sys.executable,"-S",str(HERE/"weekday_date_receipt.py"),str(EX/"plan.json"),
                              str(EX/(name+".json")),"--plan-sha256",digest],capture_output=True,text=True)
            self.assertEqual(p.returncode,code,p.stderr)
            self.assertEqual(len(json.loads(p.stdout)["mismatch_ids"]),failures)
