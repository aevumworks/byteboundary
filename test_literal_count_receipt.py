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


    def test_utf8_nonempty_equivalence_and_chunked_length(self):
        from itertools import product
        chars=("a","é","鹈","🙂","\u0301","\x00")
        texts=["".join(p) for n in range(4) for p in product(chars,repeat=n)]
        patterns=["".join(p) for n in range(3) for p in product(chars,repeat=n)]
        rows=[{"id":str(i),"text":v} for i,v in enumerate(texts)]
        for pattern in patterns:
            for unit in ("codepoint","utf8-byte"):
                plan={"unit":unit,"pattern":pattern,"rows":rows}
                native={str(i):(v.count(pattern) if unit=="codepoint" else
                                 v.encode("utf-8").count(pattern.encode("utf-8")))
                        for i,v in enumerate(texts)}
                self.assertEqual(exact_counts(plan),native)
        # Include matches across validation-chunk boundaries and a malformed
        # scalar at the very end, after an earlier row already matched.
        long="鹈"*16383+"a🙂"+"a"*16383+"🙂"
        for pattern in ("","a🙂","🙂","鹈鹈"):
            plan={"unit":"utf8-byte","pattern":pattern,
                  "rows":[{"id":"long","text":long}]}
            self.assertEqual(exact_counts(plan),{"long":long.encode().count(pattern.encode())})
        for unit in ("codepoint","utf8-byte"):
            plan={"unit":unit,"pattern":"a","rows":[{"id":"ok","text":"a"},
                  {"id":"bad","text":long+"\ud800"}]}
            with self.assertRaises(UnicodeError):
                exact_counts(plan)
            with self.assertRaises(UnicodeError):
                exact_counts(dict(plan,pattern="\udfff"))

    def test_consumed_ledger_matches_independent_roster_oracle(self):
        from itertools import product
        source={"unit":"codepoint","pattern":"é","rows":[
            {"id":"a","text":"éé"},{"id":"b","text":None},{"id":"中","text":"e\u0301"}]}
        values={"a":2,"b":None,"中":0}
        for size in range(4):
            for roster in product(("a","b","中","extra"),repeat=size):
                for counts in product((None,0,2),repeat=size):
                    observed=[{"id":k,"count":v} for k,v in zip(roster,counts)]
                    if len(set(roster))!=len(roster):
                        with self.assertRaises(ValueError):receipt(source,observed)
                        continue
                    result=dict(zip(roster,counts))
                    missing=len(values.keys()-result.keys());extra=len(result.keys()-values.keys())
                    wrong=sum(values[k]!=result[k] for k in values.keys()&result.keys())
                    self.assertEqual(receipt(source,observed),{
                      "expected_rows":3,"observed_rows":size,"missing":missing,"extra":extra,
                      "wrong_counts":wrong,"accepted":not (missing or extra or wrong)})
        with self.assertRaises(ValueError):
            receipt(source,[{"id":"extra","count":0},{"id":"a","count":True}])
        self.assertEqual(exact_counts(source),values)
