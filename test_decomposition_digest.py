import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import unicodedata as ud

from decomposition_digest import receipt,compare,MAX_CHUNK


class DecompositionDigestTests(unittest.TestCase):
    def test_every_byte_cut_against_whole_native_normalization(self):
        text="\ufeffé\u0323가ﬃ鹈鹕🚲\r\n\u0301\u0323"
        raw=text.encode()
        for form in ("NFD","NFKD","NFC","NFKC"):
            expected=ud.normalize(form,text).encode()
            for cut in range(len(raw)+1):
                result=receipt([raw[:cut],b"",raw[cut:]],form=form)
                self.assertEqual(result["raw_sha256"],hashlib.sha256(raw).hexdigest())
                self.assertEqual(result["normalized_sha256"],hashlib.sha256(expected).hexdigest())
                self.assertEqual(result["normalized_bytes"],len(expected))
            result=receipt([bytes([i]) for i in raw],form=form)
            self.assertEqual(result["normalized_sha256"],hashlib.sha256(expected).hexdigest())
    def test_policy_distinguishes_raw_canonical_and_compatibility(self):
        def check(x,y,form):
            return compare(receipt([x.encode()],form=form),receipt([y.encode()],form=form))
        a=check("é","e\u0301","NFD")
        self.assertFalse(a["raw_digest_matches"])
        self.assertTrue(a["normalized_digest_matches"])
        self.assertFalse(check("ﬃ","ffi","NFD")["normalized_digest_matches"])
        self.assertTrue(check("ﬃ","ffi","NFKD")["normalized_digest_matches"])
        for a,b in (("\ufeffabc","abc"),("a\r\n","a\n"),("a","A")):
            self.assertFalse(check(a,b,"NFD")["normalized_digest_matches"])
    def test_unavailable_after_valid_prefix(self):
        for raw in (b"A\xc3",b"A\xf0\x9f",b"A\xed\xa0\x80",b"A\xff"):
            with self.assertRaises(ValueError):receipt([raw[:-1],raw[-1:]],form="NFD")
        with self.assertRaises(ValueError):receipt([b"abc"],form="NFD",max_input=2)
        with self.assertRaises(ValueError):receipt(["ﬃ".encode()],form="NFKD",max_output=2)
        with self.assertRaises(ValueError):receipt(["a\u0301\u0323".encode()],form="NFD",max_nonstarters=1)
        with self.assertRaises(ValueError):receipt([b"a"*(MAX_CHUNK+1)],form="NFD")
    def test_composition_policy_and_carry_budgets(self):
        raw="\u1100\u1161\u11a8".encode()
        for form in ("NFC","NFKC"):
            r=receipt([bytes([x]) for x in raw],form=form,max_retained_scalars=3)
            self.assertEqual(r["normalized_sha256"],hashlib.sha256("각".encode()).hexdigest())
            self.assertEqual(r["max_retained_scalars"],3)
            self.assertNotIn("max_retained_nonstarters",r)
            with self.assertRaises(ValueError):receipt([raw],form=form,max_retained_scalars=2)
            with self.assertRaises(ValueError):receipt([raw],form=form,max_nonstarters=3)
            with self.assertRaises(ValueError):receipt([raw,b"\xc3"],form=form)
        with self.assertRaises(ValueError):receipt([raw],form="NFD",max_retained_scalars=3)
        with self.assertRaises(ValueError):receipt([raw],form="NFC",max_retained_scalars=0)
        for form,expected in (("NFC",False),("NFKC",True)):
            result=compare(receipt(["ﬃ".encode()],form=form),receipt([b"ffi"],form=form))
            self.assertEqual(result["normalized_digest_matches"],expected)
        with tempfile.TemporaryDirectory() as tmp:
            a,b=(Path(tmp)/name for name in ("before.txt","after.txt"))
            a.write_bytes(raw);b.write_bytes("각".encode())
            cmd=[sys.executable,"-B","decomposition_digest.py",str(a),str(b),
                 "--form","NFC","--chunk-bytes","1"]
            p=subprocess.run(cmd+["--max-retained-scalars","3"],capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue(json.loads(p.stdout)["normalized_digest_matches"])
            for flags in (["--max-retained-scalars","2"],["--max-nonstarters","3"]):
                p=subprocess.run(cmd+flags,capture_output=True)
                self.assertEqual(p.returncode,2,p.stderr)
                self.assertEqual(p.stdout,b"")
            self.assertEqual(a.read_bytes(),raw)
            self.assertEqual(b.read_bytes(),"각".encode())

    def test_file_cli_only_outputs_final_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=(Path(tmp)/name for name in ("before.txt","after.txt"))
            a.write_bytes("é".encode());b.write_bytes("e\u0301".encode())
            cmd=[sys.executable,"-B","decomposition_digest.py",str(a),str(b),
                 "--form","NFD","--chunk-bytes","1"]
            proc=subprocess.run(cmd,capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertTrue(json.loads(proc.stdout)["normalized_digest_matches"])
            b.write_bytes(b"e")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            b.write_bytes(b"e\xc3")
            proc=subprocess.run(cmd,capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertEqual(proc.stdout,b"")


if __name__=="__main__":unittest.main()
