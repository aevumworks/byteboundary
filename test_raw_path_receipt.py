import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from raw_path_receipt import review

class RawPathTest(unittest.TestCase):
    def setUp(self):
        self.paths=[b"./x-\xfe",b"./x-\xef\xbf\xbd",b"./x\nnewline",b"./dir/back\\slash"]
        self.plan={"relative_path_hex":[x.hex() for x in self.paths]}
    def test_byte_identity_even_when_display_collides(self):
        self.assertTrue(review(self.plan,b"\0".join(self.paths)+b"\0")["matched"])
        alias=[self.paths[1],*self.paths[1:]]
        result=review(self.plan,b"\0".join(alias)+b"\0")
        self.assertFalse(result["matched"])
        self.assertEqual(result["approved_count"],result["delivered_count"])
        self.assertEqual(result["missing"],[{"hex":self.paths[0].hex(),"count":1}])
        self.assertEqual(result["duplicates"],[{"hex":self.paths[1].hex(),"count":2}])
    def test_malformed(self):
        for data in (b"./a",b"\0",b"absolute\0",b"./../f\0",b"./x//y\0",b"\x1b[0m./x\0"):
            with self.assertRaises(ValueError):review(self.plan,data)
        self.assertTrue(review({"relative_path_hex":[]},b"")["matched"])
        with self.assertRaises(ValueError):review({"relative_path_hex":["2e2f41","2e2f41"]},b"")
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"plan.json";p.write_text(json.dumps(self.plan))
            out=Path(d)/"paths.nul";pin=hashlib.sha256(p.read_bytes()).hexdigest()
            args=[sys.executable,"-S","-B",str(Path(__file__).with_name("raw_path_receipt.py")),str(p),str(out),"--plan-sha256",pin]
            for data,code in ((b"\0".join(self.paths)+b"\0",0),(b"./x-\xef\xbf\xbd\0",1),(b"./bad",2)):
                out.write_bytes(data);self.assertEqual(subprocess.run(args,capture_output=True).returncode,code)
            self.assertEqual(subprocess.run(args[:-1]+["0"*64],capture_output=True).returncode,2)
