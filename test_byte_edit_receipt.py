import unittest
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from byte_edit_receipt import check, digest


class ByteEditReceiptTest(unittest.TestCase):
    def test_exact_bytes_and_first_difference(self):
        source = "开头\r\nrow\r\n末尾".encode()
        start = source.index(b"row")
        plan = {"source_sha256":digest(source),"edits":[{"start":start,"end":start+3,"replacement_hex":"6e65770d"}]}
        expected = source[:start]+b"new\r"+source[start+3:]
        self.assertTrue(check(source,expected,plan)["matches"])
        self.assertEqual(check(source,expected.replace(b"new\r",b"new"),plan)["first_difference_byte"],start+4)
        self.assertEqual(check(source,expected+b"x",plan)["first_difference_byte"],len(expected))
        self.assertEqual(check(source,expected[:2],plan)["first_difference_byte"],2)

    def test_nonoverlapping_multiple_edits(self):
        src=b"abcdef"
        plan={"source_sha256":digest(src),"edits":[{"start":0,"end":1,"replacement_hex":""},{"start":4,"end":4,"replacement_hex":"2b"}]}
        r=check(src,b"bcd+ef",plan)
        self.assertTrue(r["matches"])
        self.assertEqual(r["expected_sha256"],digest(b"bcd+ef"))

    def test_refuse_ambiguous_and_wrong_pin(self):
        src=b"x"
        for edits in ([{"start":0,"end":0,"replacement_hex":"00"},{"start":0,"end":1,"replacement_hex":""}],
                     [{"start":True,"end":1,"replacement_hex":""}],
                     [{"start":0,"end":1,"replacement_hex":"0a "}]):
            with self.assertRaises(ValueError):
                check(src,b"",{"source_sha256":digest(src),"edits":edits})
        with self.assertRaises(ValueError):
            check(src,b"",{"source_sha256":"0"*64,"edits":[]})

    def test_cli_is_read_only_and_requires_plan_pin(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"source.txt"; candidate=root/"candidate.txt"; plan=root/"plan.json"
            source.write_bytes(b"a\r\nb"); candidate.write_bytes(b"a\r\nB")
            plan.write_bytes(json.dumps({"source_sha256":digest(source.read_bytes()),
                "edits":[{"start":3,"end":4,"replacement_hex":"42"}]}).encode())
            pin=digest(plan.read_bytes())
            def run(sha):
                return subprocess.run([sys.executable,"-S","-B","byte_edit_receipt.py",str(source),
                                       str(candidate),str(plan),"--require-plan-sha256",sha],capture_output=True)
            old=[x.read_bytes() for x in (source,candidate,plan)]
            valid=run(pin)
            self.assertEqual(valid.returncode,0)
            self.assertTrue(json.loads(valid.stdout)["matches"])
            self.assertEqual(run("0"*64).returncode,2)
            self.assertEqual([x.read_bytes() for x in (source,candidate,plan)],old)


if __name__ == "__main__":
    unittest.main()
