import ast
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from python_ast_receipt import receipt

class PythonASTTests(unittest.TestCase):
    def test_format_only(self):
        a=b'with ((a,b)) as c: pass'
        b=b'with (a, b) as c:\n    pass\n'
        self.assertTrue(receipt(a,b)['matches'])
    def test_tuple_vs_items(self):
        r=receipt(b'with ((a,b)): pass',b'with (a,b): pass')
        self.assertFalse(r['matches'])
        self.assertTrue(any(x['reason']=='list_length' for x in r['first_differences']))
    def test_value_type_and_type_comments(self):
        self.assertFalse(receipt(b'v = 1',b'v = True')['matches'])
        self.assertFalse(receipt(b'v = None # type: int',b'v = None # type: str')['matches'])
    def test_no_execution(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a.py',Path(d)/'b.py'
            text=b"raise RuntimeError('never execute')\n";a.write_bytes(text);b.write_bytes(text)
            cmd=[sys.executable,'-S','-B',str(Path(__file__).with_name('python_ast_receipt.py')),str(a),str(b)]
            p=subprocess.run(cmd,capture_output=True);self.assertEqual(p.returncode,0)
            data=json.loads(p.stdout);self.assertTrue(data['matches']);self.assertNotIn('never execute',p.stdout.decode())
            self.assertEqual(a.read_bytes(),text)
