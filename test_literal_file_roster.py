import unittest
from literal_file_roster import review
from literal_file_roster_replay import TEXTS,SELECTED


class RosterTests(unittest.TestCase):
    def test_missing_and_extra(self):
        p=dict(literal="needle",texts=TEXTS,selected=SELECTED["*.ts"])
        good=["app.ts","src/a.ts","docs/语言 x.ts"]
        self.assertTrue(review(p,good)["matched"])
        r=review(p,good[1:]+["src/b.tsx"])
        self.assertEqual(r["missing"],["app.ts"])
        self.assertEqual(r["extra"],["src/b.tsx"])
        for x in [good+good,["../app.ts"],["./app.ts"]]:
            with self.assertRaises(ValueError):review(p,x)
        p["selected"]=["missing.ts"]
        with self.assertRaises(ValueError):review(p,[])

    def test_literal_not_regex(self):
        p=dict(literal="a.b",texts={"file":"axb","other":"a.b"},selected=["file","other"])
        self.assertEqual(review(p,[])["missing"],["other"])

    def test_cli_plan_pin_and_empty_report(self):
        import hashlib,json,subprocess,sys,tempfile
        from pathlib import Path
        plan=dict(literal="needle",texts=TEXTS,selected=SELECTED["*.ts"])
        raw=json.dumps(plan).encode("utf8")
        pin=hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as t:
            p,o=Path(t)/"p.json",Path(t)/"o.json"
            p.write_bytes(raw)
            for hits,digest,code in [(["app.ts","src/a.ts","docs/语言 x.ts"],pin,0),
                                      ([],pin,1),([], "0"*64,2)]:
                o.write_text(json.dumps(hits),encoding="utf8")
                r=subprocess.run([sys.executable,"-O","-S","-B",str(Path(__file__).with_name("literal_file_roster.py")),
                                  str(p),str(o),"--require-plan-sha256",digest],
                                 capture_output=True,timeout=10)
                self.assertEqual(r.returncode,code,r.stderr)
