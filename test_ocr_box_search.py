import random
import unittest
from ocr_box_search import BoxSearch
from ocr_box_search_native import BOXES,QUERIES,oracle

class SearchTest(unittest.TestCase):
    def test_literal_box_positions(self):
        index=BoxSearch(BOXES)
        try:
            for query in QUERIES:self.assertEqual(index.search(query),oracle(query))
            self.assertNotIn("e",{r["asset"] for r in index.search("卡详情")})
            self.assertEqual([r["first_codepoint"] for r in index.search("𠀀") if r["asset"]=="g"],[2])
        finally:index.close()
    def test_seeded_cases(self):
        rng=random.Random(82);chars="卡详情𠀀a%é\u0301"
        rows=[{"asset":str(i//2),"box":str(i),"text":"".join(rng.choice(chars) for _ in range(rng.randrange(25)))} for i in range(1000)]
        index=BoxSearch(rows)
        try:
            for _ in range(128):
                query="".join(rng.choice(chars) for _ in range(rng.randrange(1,5)))
                self.assertEqual(index.search(query),oracle(query,rows))
        finally:index.close()
    def test_guards(self):
        with self.assertRaises(ValueError):BoxSearch(BOXES+[BOXES[0]])
        with self.assertRaises(ValueError):BoxSearch([{"asset":"a","box":"b","text":"x\0y"}])

    def test_cli_keeps_source(self):
        import json,subprocess,sys
        from pathlib import Path
        p=Path(__file__).with_name("ocr-box-demo.json")
        before=p.read_bytes()
        r=subprocess.run([sys.executable,"-S","-B","ocr_box_search.py",str(p),"--query","卡","--query","卡详情"],
                         capture_output=True,text=True,timeout=10)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual([len(x["matches"]) for x in json.loads(r.stdout)["reports"]],[14,3])
        self.assertEqual(before,p.read_bytes())
