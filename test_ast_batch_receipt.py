import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from ast_batch_receipt import review_manifest
from build_ast_batch import build

ROOT=Path(__file__).resolve().parent
PYZ=ROOT/'examples/ast-batch/ast-batch.pyz'

class ASTBatchTests(unittest.TestCase):
    def test_reproducible_archive(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'rebuilt.pyz';build(p)
            self.assertEqual(p.read_bytes(),PYZ.read_bytes())
    def test_package_demo_is_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'tool.pyz';p.write_bytes(PYZ.read_bytes())
            out=subprocess.run([sys.executable,'-S','-B',str(p),'--demo'],cwd=d,capture_output=True)
            self.assertEqual(out.returncode,1)
            self.assertEqual([r['status'] for r in json.loads(out.stdout)['pairs']],['match','structural_difference','missing_file'])
    def test_real_source_and_zipapp(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'原文件.py').write_bytes(b'v=1\n');(p/'新文件.py').write_bytes(b'v = 1\n')
            pin=hashlib.sha256(b'v=1\n').hexdigest();row={'id':'A','original':'原文件.py','delivered':'新文件.py','original_sha256':pin}
            manifest=p/'plan.json';manifest.write_text(json.dumps([row]),encoding='utf8')
            cmd=[sys.executable,'-S','-B',str(PYZ),str(manifest)]
            for original,delivered,expected,code in [(b'v=1\n',b'v = 1\n','match',0),(b'v=1\n',b'v=True\n','structural_difference',1),(b'v=2\n',b'v = 1\n','original_changed',1),(b'v=1\n',b'v =','unavailable',1)]:
                (p/'原文件.py').write_bytes(original);(p/'新文件.py').write_bytes(delivered)
                out=subprocess.run(cmd,capture_output=True);self.assertEqual(out.returncode,code)
                self.assertEqual(json.loads(out.stdout)['pairs'][0]['status'],expected)
                self.assertEqual(review_manifest(manifest),json.loads(out.stdout))
                self.assertEqual((p/'原文件.py').read_bytes(),original);self.assertEqual((p/'新文件.py').read_bytes(),delivered)
            row['delivered']='../other.py';manifest.write_text(json.dumps([row]))
            with self.assertRaises(ValueError):review_manifest(manifest)
    def test_duplicate_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            m=Path(d)/'plan.json';m.write_text('[{"id":"a","id":"b"}]')
            with self.assertRaises(ValueError):review_manifest(m)
