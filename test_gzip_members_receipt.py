import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zlib

from gzip_members_receipt import receipt,qualify


class GzipMemberTests(unittest.TestCase):
    def fixture(self):
        # Three independently compressed, synthetic data shards; middle member is empty.
        values=[b"first\n"*100,b"",("沪市🚲\n"*100).encode()]
        pieces=[gzip.compress(v,mtime=0) for v in values]
        return values,pieces,b"".join(pieces)

    def test_native_members_and_every_two_chunk_boundary(self):
        values,pieces,raw=self.fixture()
        all_bytes=b"".join(values)
        expected=hashlib.sha256(all_bytes).hexdigest()
        self.assertEqual(gzip.decompress(raw),all_bytes)
        self.assertEqual(zlib.decompress(raw,31),values[0])
        self.assertNotEqual(zlib.decompress(raw,31),all_bytes)
        result=receipt([raw])
        self.assertEqual(result["member_count"],3)
        self.assertEqual(result["sha256"],expected)
        self.assertEqual(result["decoded_bytes"],len(all_bytes))
        offset=0
        for member,piece,value in zip(result["members"],pieces,values):
            self.assertEqual(member,{"start":offset,"end":offset+len(piece),
                            "decoded_bytes":len(value),"sha256":hashlib.sha256(value).hexdigest()})
            offset+=len(piece)
        for cut in range(len(raw)+1):
            self.assertEqual(receipt([raw[:cut],b"",raw[cut:]]),result)
        self.assertEqual(receipt([bytes([x]) for x in raw]),result)
        self.assertEqual(receipt([raw],max_output=len(all_bytes)),result)
        print(json.dumps({"partitions":len(raw)+1,"members":3,"first_only_bytes":len(values[0]),
                          "complete_bytes":len(all_bytes),"strict_result":result}))

    def test_truncation_at_boundary_empty_member_and_invalid_suffix(self):
        values,pieces,raw=self.fixture()
        expected=hashlib.sha256(b"".join(values)).hexdigest()
        valid_short=[]
        for end in range(len(raw)):
            try:r=receipt([raw[:end]])
            except ValueError:continue
            valid_short.append(end)
            self.assertFalse(qualify(r,3,expected)["matched"])
        self.assertEqual(valid_short,[len(pieces[0]),len(pieces[0])+len(pieces[1])])
        for i in range(len(raw)-8,len(raw)):
            damaged=raw[:i]+bytes([raw[i]^1])+raw[i+1:]
            with self.assertRaises(ValueError):receipt([damaged])
        self.assertEqual(gzip.decompress(raw+b"\0\0"),gzip.decompress(raw))
        with self.assertRaises(ValueError):receipt([raw+b"\0\0"])
        with self.assertRaises(ValueError):receipt([raw+b"junk"])
        added=raw+gzip.compress(b"",mtime=0)
        self.assertEqual(receipt([added])["sha256"],expected)
        self.assertFalse(qualify(receipt([added]),3,expected)["matched"])
        for args in ({"max_input":len(raw)-1},{"max_output":len(b"".join(values))-1},{"max_members":2}):
            with self.assertRaises(ValueError):receipt([raw],**args)

    def test_empty_members_at_exact_output_budget(self):
        empty=gzip.compress(b"",mtime=0)
        result=receipt([empty,empty],max_output=0,max_members=2)
        self.assertEqual(result["decoded_bytes"],0)
        self.assertEqual(result["member_count"],2)
        self.assertEqual(result["sha256"],hashlib.sha256(b"").hexdigest())
        with self.assertRaises(ValueError):receipt([b""])
        with self.assertRaises(ValueError):receipt([empty,empty],max_output=0,max_members=1)
        with self.assertRaises(ValueError):qualify(result,expected_members=0)
        with self.assertRaises(ValueError):qualify(result,expected_sha256="not-a-digest")

    def test_cli_verified_prefix_is_not_approved_complete_sequence(self):
        values,pieces,raw=self.fixture()
        expected=hashlib.sha256(b"".join(values)).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"payload.gz"
            cmd=[sys.executable,"-S","-B","gzip_members_receipt.py",str(path),
                 "--expected-members","3","--expected-sha256",expected]
            for data,code in ((raw,0),(pieces[0],1),(raw[:-1],2),(raw+gzip.compress(b"",mtime=0),1)):
                path.write_bytes(data)
                p=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(p.returncode,code,p.stderr)
                if code==2:self.assertEqual(p.stdout,"")
                else:self.assertEqual(json.loads(p.stdout)["matched"],code==0)
                self.assertEqual(path.read_bytes(),data)


if __name__=="__main__":unittest.main()
