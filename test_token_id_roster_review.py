import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from token_id_roster_review import review


class TestRoster(unittest.TestCase):
    def test_file_outcomes(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "批准 编码.json"
            b = Path(tmp) / "观察 编码.json"
            baseline = [{"key":"first","text":"é","ids":[3,5]}, {"key":"second","text":"e\u0301","ids":[]}]
            def write(path, value):
                path.write_bytes(json.dumps(value, ensure_ascii=False).encode("utf-8"))
            write(a,baseline)
            pin = hashlib.sha256(a.read_bytes()).hexdigest()
            variants = [
                (baseline, "match", {}),
                (list(reversed(baseline)), "different", {"order_changed":True}),
                (baseline[:1], "different", {"missing_positions":[1]}),
                (baseline + [{"key":"extra","text":"a","ids":[1]}], "different", {"extra_positions":[2]}),
                ([dict(baseline[0],ids=[4,5]),baseline[1]], "different", {"ids_changed_positions":[0]}),
                ([dict(baseline[0],text="e\u0301"),baseline[1]], "different", {"text_changed_positions":[0]}),
                ([dict(baseline[0],ids=[True]),baseline[1]], "unavailable", {}),
                (baseline + baseline[:1], "unavailable", {}),
                ([], "different", {"missing_positions":[0,1]}),
            ]
            for rows,status,details in variants:
                with self.subTest(status=status,details=details):
                    write(b,rows)
                    before = b.read_bytes()
                    result = review(a,b,pin)
                    self.assertEqual(result["status"],status)
                    for key,value in details.items():
                        self.assertEqual(result[key],value)
                    self.assertEqual(b.read_bytes(),before)
                    self.assertEqual(hashlib.sha256(a.read_bytes()).hexdigest(),pin)
            self.assertEqual(review(a,b,"0"*64),{"status":"unavailable"})
            b.write_text('[{"key":"x","key":"y","text":"a","ids":[1]}]')
            self.assertEqual(review(a,b,pin),{"status":"unavailable"})


if __name__ == "__main__":
    unittest.main()
