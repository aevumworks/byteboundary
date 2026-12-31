import json
from pathlib import Path
import unittest
from token_coverage_receipt import audit

class TokenCoverageTests(unittest.TestCase):
    def test_utf8_exact_byte_identity(self):
        for text,spans in [("",[]),("猫é😀 ",[(0,1),(1,3),(3,4)]),("e\u0301",[(0,2)])]:
            r=audit(text,spans,text.encode())
            self.assertTrue(r["accepted"])
            self.assertEqual(r["source_bytes"],len(text.encode()))
            self.assertEqual(r["source_sha256"],r["decoded_sha256"])
    def test_same_counts_do_not_prove_identity(self):
        r=audit("a猫",[(0,2)],"b狗".encode())
        self.assertEqual(r["source_bytes"],r["decoded_bytes"])
        self.assertTrue(r["coverage_complete"])
        self.assertFalse(r["accepted"])
    def test_gaps_and_invalid_spans(self):
        self.assertFalse(audit("a b",[(0,1),(2,3)],b"a b")["accepted"])
        self.assertFalse(audit("a b",[(0,1),(2,3)],b"ab")["accepted"])
        for spans in [[(1,3),(0,1)],[(0,2),(1,3)],[(0,4)],[(0,0)],[(False,1)]]:
            with self.assertRaises(ValueError): audit("abc",spans,b"abc")
    def test_archived_native_counts(self):
        for tag in ("013","014"):
            data=json.loads((Path(__file__).parent/f"observed-tiktoken-coverage-{tag}.json").read_text())
            self.assertEqual(data["inputs_per_pattern"],16)
            rows=list(data["rows"].values())
            self.assertEqual(sum(r["native_exact"] for r in rows),96)
            self.assertEqual(sum(r["full_match_control_exact"] for r in rows),96)
            self.assertEqual(sum(r["educational_exact"] for r in rows),46)
            self.assertEqual(sum(r["educational_mismatch"] for r in rows),35)
            self.assertEqual(sum(r["educational_errors"] for r in rows),15)
            self.assertEqual(data["rows"]["nested-single"]["training"],"same-ranks")
            self.assertEqual(data["rows"]["nested-single"]["educational_mismatch"],7)
