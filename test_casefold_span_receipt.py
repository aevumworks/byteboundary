import hashlib,itertools,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from casefold_span_receipt import locate
from casefold_span_replay import run

ROOT=Path(__file__).resolve().parent
class CasefoldSpanTests(unittest.TestCase):
    def test_exhaustive_whole_scalar_substrings(self):
        alphabet=("a","A","s","ß","İ","i","\u0307","ﬃ","Σ","ς","🦤")
        queries=("a","s","ss","i","i\u0307","fi","ffi","σ","🦤")
        for length in range(4):
            for chars in itertools.product(alphabet,repeat=length):
                source="".join(chars)
                for q in queries:
                    expected=[[len(source[:i].encode()),len(source[:j].encode())]
                              for i in range(len(source)) for j in range(i+1,len(source)+1)
                              if source[i:j].casefold()==q.casefold()]
                    self.assertEqual(locate(source.encode(),q.encode())["spans"],expected)
    def test_sparse_long_source_and_ascii_overlap(self):
        text="甲🦤"+"x"*30000+"ß"+"y"*30000+"ﬃ"
        raw=text.encode()
        prefix=len(("甲🦤"+"x"*30000).encode())
        out=locate(raw,b"s")
        self.assertEqual((out["spans"],out["partial_fold_hits"],out["folded_hits"]),([],2,2))
        self.assertEqual(locate(raw,b"ss")["spans"],[[prefix,prefix+2]])
        self.assertEqual(locate(raw,b"ffi")["spans"],[[len(raw)-3,len(raw)]])
        self.assertEqual(locate(raw,b"absent")["folded_hits"],0)
        self.assertEqual(locate(b"AAAaa",b"aa")["spans"],[[0,2],[1,3],[2,4],[3,5]])
        self.assertEqual(len(locate(b"a"*4096,b"a")["spans"]),4096)

    def test_recorded_native_replay_and_boundaries(self):
        d=run();expected=json.loads((ROOT/"observed-casefold-spans.json").read_text())
        self.assertEqual(d,expected)
        self.assertEqual(sum(c["folded_hits"] for c in d["cases"]),22)
        self.assertEqual(sum(len(c["exact_spans"]) for c in d["cases"]),18)
        self.assertEqual(sum(c["partial_fold_hits"] for c in d["cases"]),4)
        self.assertEqual(sum(c["naive_valid_slices"] for c in d["cases"]),8)
        for source,query in [(b"\xff",b"a"),(b"a",b""),(b"a",b"\xff"),(b"a"*4097,b"a")]:
            with self.assertRaises(ValueError):locate(source,query)
        with tempfile.TemporaryDirectory(prefix="字节 review ") as td:
            p=Path(td);a=p/"source.txt";b=p/"query.txt";a.write_bytes("ßs".encode());b.write_bytes(b"s")
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"casefold_span_receipt.py"),str(a),str(b),"--require-source-sha256",pin]
            r=subprocess.run(cmd,capture_output=True,check=True)
            self.assertEqual(json.loads(r.stdout)["spans"],[[2,3]])
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True).returncode,2)
if __name__=="__main__":unittest.main()
