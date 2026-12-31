import itertools
import json
from pathlib import Path
import unittest
from literal_replace_budget import replace_literal


class BudgetTests(unittest.TestCase):
    def test_archived_native(self):
        texts = ["AaAa","aaa","ABCabcx","x.x.X","a\\a\\A","",None]
        for version,file in (("2.2.3","old-nonempty.json"),("3.1.2","new-nonempty.json")):
            data=json.loads(Path(__file__).with_name(file).read_text())
            self.assertEqual(data["pandas"],version)
            self.assertEqual(data["calls"],144)
            self.assertEqual(len(data["rows"]),144)
            cases=set()
            for row in data["rows"]:
                case=(row["dtype"],row["pattern"],row["count"],row["case"])
                cases.add(case)
                expected=[replace_literal(t,row["pattern"],"X",row["count"],row["case"]) for t in texts]
                self.assertEqual(expected,row["expected"])
                self.assertEqual(row["different"],[i for i,(a,b) in enumerate(zip(expected,row["actual"])) if a!=b])
                if row["different"]:
                    self.assertEqual((row["count"],row["case"]),(0,False))
            self.assertEqual(len(cases),144)
            self.assertEqual(sum(bool(r["different"]) for r in data["rows"]),15)
            self.assertEqual(sum(len(r["different"]) for r in data["rows"]),33)

    def test_literal_controls(self):
        for t in ("aaaa","AaA","a.a","a\\a",""):
            for p,n in itertools.product(("a","aa",".","\\"),(-1,0,1,2)):
                self.assertEqual(replace_literal(t,p,"$1",n),t.replace(p,"$1",n))
        self.assertEqual(replace_literal("aAaA","AA","!",1,False),"!aA")
        self.assertIsNone(replace_literal(None,"a","b",0,False))
        for args in (("a","","b",0),("é","a","b",0),("a","a","b",True)):
            with self.assertRaises(ValueError):
                replace_literal(*args)


if __name__=="__main__":
    unittest.main()
