import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from gzip_members_receipt import receipt
from gzip_member_manifest import compile_manifest,compare,read_manifest,validate


class GzipManifestTests(unittest.TestCase):
    def test_actual_same_count_and_digest_wrong_member_boundaries(self):
        # Source-shard expectations are independently computed before compression.
        parts=[b"alpha\n"*50,b"",("沪市\n"*50).encode()]
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            paths=[]
            for i,data in enumerate(parts):
                path=root/str(i);path.write_bytes(data);paths.append(path)
            manifest=compile_manifest(paths)
            self.assertEqual(manifest["decoded_sha256"],hashlib.sha256(b"".join(parts)).hexdigest())
            self.assertEqual([m["decoded_bytes"] for m in manifest["members"]],[len(x) for x in parts])
            original=b"".join(gzip.compress(v,compresslevel=1,mtime=0) for v in parts)
            recompressed=b"".join(gzip.compress(v,compresslevel=9,mtime=123) for v in parts)
            moved_empty=b"".join(gzip.compress(v,mtime=0) for v in [parts[0],parts[2],b""])
            shifted_boundary=b"".join(gzip.compress(v,mtime=0) for v in [parts[0][:-1],parts[0][-1:],parts[2]])
            self.assertNotEqual(original,recompressed)
            cmd=[sys.executable,"-S","-B","gzip_member_manifest.py"]
            built=subprocess.run(cmd+["compile",*[str(x) for x in paths]],capture_output=True,check=True)
            self.assertEqual(json.loads(built.stdout),manifest)
            approve=root/"approved.json";approve.write_bytes(built.stdout)
            delivery=root/"delivery.gz"
            results=[]
            for name,raw,expected in (("original",original,[]),("recompressed",recompressed,[]),
                    ("moved_empty",moved_empty,[2,3]),("shifted_boundary",shifted_boundary,[1,2])):
                self.assertEqual(gzip.decompress(raw),b"".join(parts))
                received=receipt([raw])
                r=compare(manifest,received)
                self.assertTrue(r["count_matches"] and r["decoded_sha256_matches"])
                self.assertEqual([x["member"] for x in r["member_differences"]],expected)
                self.assertEqual(r["matched"],not expected)
                delivery.write_bytes(raw)
                p=subprocess.run(cmd+["verify",str(approve),str(delivery)],capture_output=True)
                self.assertEqual(p.returncode,int(bool(expected)),p.stderr)
                self.assertEqual(json.loads(p.stdout),r)
                self.assertEqual(delivery.read_bytes(),raw)
                results.append({"name":name,"count_matches":r["count_matches"],
                                "decoded_sha256_matches":r["decoded_sha256_matches"],
                                "member_differences":[x["member"] for x in r["member_differences"]]})
            self.assertEqual([x.read_bytes() for x in paths],parts)
            print(json.dumps(results))

    def test_malformed_manifest_and_unavailable_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"manifest.json"
            p.write_text('{"version":1,"version":1}')
            with self.assertRaises(ValueError):read_manifest(p)
            with self.assertRaises(ValueError):validate({"version":True,"members":[],"decoded_sha256":"0"*64})
            empty=Path(td)/"empty";empty.write_bytes(b"")
            m=compile_manifest([empty])
            self.assertTrue(compare(m,receipt([gzip.compress(b"",mtime=0)]))["matched"])
            p.write_text(json.dumps(m))
            truncated=Path(td)/"broken.gz";truncated.write_bytes(gzip.compress(b"")[:-1])
            proc=subprocess.run([sys.executable,"-S","-B","gzip_member_manifest.py","verify",str(p),str(truncated)],
                                capture_output=True)
            self.assertEqual(proc.returncode,2)
            self.assertEqual(proc.stdout,b"")

    @unittest.skipUnless(shutil.which("gzip"),"optional actual native GNU gzip")
    def native_gnu_gzip_independent_producer(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);parts=[b"one\n",b"",b"two\n"];paths=[]
            for i,data in enumerate(parts):
                p=root/str(i);p.write_bytes(data);paths.append(p)
            raw=b"".join(subprocess.check_output(["gzip","-n","-c",str(p)],timeout=20) for p in paths)
            self.assertTrue(compare(compile_manifest(paths),receipt([raw]))["matched"])
            self.assertEqual(subprocess.check_output(["gzip","-dc"],input=raw,timeout=20),b"".join(parts))
