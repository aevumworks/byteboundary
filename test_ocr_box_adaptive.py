import random
import sqlite3
import unittest
from ocr_box_search import BoxSearch,AdaptiveBoxSearch
from ocr_box_adaptive_benchmark import corpus,oracle

class AdaptiveTest(unittest.TestCase):
    def test_dense_selective_empty_and_reordered_queries(self):
        rows,queries=corpus()
        a=AdaptiveBoxSearch(rows);b=BoxSearch(rows)
        try:
            trace=[];a.db.set_trace_callback(trace.append)
            for q in queries:
                self.assertEqual(a.search(q),oracle(rows,q))
                self.assertEqual(a.search(q),b.search(q))
            self.assertTrue(any("FROM boxes WHERE instr" in t for t in trace))
            self.assertTrue(any("FROM postings JOIN boxes" in t for t in trace))
            self.assertFalse(any("count(*) FROM postings" in t for t in trace))
            with self.assertRaises(sqlite3.OperationalError):
                a.db.execute("UPDATE boxes SET content='changed'")
        finally:a.close();b.close()

    def test_seeded_mixed_unicode(self):
        rng=random.Random(535)
        chars="卡详情𠀀a%é\u0301"
        rows=[{"asset":str(i//2),"box":str(i),"text":"".join(rng.choice(chars) for _ in range(rng.randrange(25)))} for i in range(800)]
        a=AdaptiveBoxSearch(rows)
        try:
            for _ in range(256):
                q="".join(rng.choice(chars) for _ in range(rng.randrange(1,5)))
                self.assertEqual(a.search(q),oracle(rows,q))
        finally:a.close()
