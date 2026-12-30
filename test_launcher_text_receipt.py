import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from launcher_text_receipt import inspect


class LauncherTextTests(unittest.TestCase):
    def test_declaration_matrix_and_unsupported(self):
        for runtime in ("node","python3"):
            a=b"#!/usr/bin/env "+runtime.encode()
            for raw,ok in ((a+b"\n",True),(b"\xef\xbb\xbf"+a+b"\n",False),
                           (a+b"\r\n",False),(a,False),(a+b"\n\xff",False),
                           (a+b" --arg\n",False)):
                result=inspect(raw,runtime)
                self.assertEqual(result["matches"],ok)
                self.assertFalse(result["source_executed"])
                self.assertEqual(result["sha256"],hashlib.sha256(raw).hexdigest())
        with self.assertRaises(ValueError):inspect(b"", "node")
        with self.assertRaises(ValueError):inspect(b"x", "sh")

    def test_cli_read_only(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"带 空格.js"
            source=b"\xef\xbb\xbf#!/usr/bin/env node\n"
            path.write_bytes(source)
            r=subprocess.run([sys.executable,"-O","-S","-B",str(Path(__file__).with_name("launcher_text_receipt.py")),
                              str(path),"--runtime","node"],capture_output=True,timeout=10)
            self.assertEqual(r.returncode,1,r.stderr)
            self.assertEqual(json.loads(r.stdout),inspect(source,"node"))
            self.assertEqual(path.read_bytes(),source)
