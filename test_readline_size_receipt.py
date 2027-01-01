import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from readline_size_receipt import expected,review

class ReadSizeTests(unittest.TestCase):
    def test_partial_lines(self):
        calls=[{'operation':'readline','size':2},{'operation':'readline','size':-1}]
        self.assertEqual(expected('hello\n',calls),['he','llo\n'])
        self.assertFalse(review('hello\n',calls,['hello\n',''])['matches'])
    def test_unicode_and_zero(self):
        calls=[{'operation':'readline','size':0},{'operation':'readline','size':2},{'operation':'read','size':-1}]
        self.assertEqual(expected('甲😀乙\n',calls),['','甲😀','乙\n'])
    def test_scope(self):
        with self.assertRaises(ValueError):expected('abc',[{'operation':'seek','size':1}])
        with self.assertRaises(ValueError):review('abc',[{'operation':'read','size':1}],[])
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/'source.txt';f.write_bytes(b'hello\r\n')
            trace=p/'trace.json';trace.write_text(json.dumps({'calls':[{'operation':'readline','size':2}],'observed':['hello\r\n']}))
            cmd=[sys.executable,'-S','-B',str(Path(__file__).with_name('readline_size_receipt.py')),str(f),str(trace)]
            out=subprocess.run(cmd,capture_output=True);self.assertEqual(out.returncode,1)
            self.assertEqual(json.loads(out.stdout)['mismatch_count'],1)
            self.assertEqual(f.read_bytes(),b'hello\r\n')
