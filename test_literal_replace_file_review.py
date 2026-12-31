import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from literal_replace_file_review import review


class FileTests(unittest.TestCase):
    def test_approved_zero_budget_and_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"批准 文本.json"
            output=Path(tmp)/"输出 文本.json"
            rows=[{"id":"first","text":"AaAa"},{"id":"second","text":None},{"id":"third","text":""}]
            plan={"pattern":"a","replacement":"X","count":0,"case":False,"rows":rows}
            def write(path,value):
                path.write_bytes(json.dumps(value,ensure_ascii=False).encode("utf-8"))
            write(source,plan)
            pin=hashlib.sha256(source.read_bytes()).hexdigest()
            variants=[
                (rows,"match",{}),
                ([dict(rows[0],text="XXXX"),*rows[1:]],"different",{"changed_positions":[0]}),
                ([rows[2],rows[0],rows[1]],"different",{"order_changed":True}),
                (rows[1:],"different",{"missing_positions":[0]}),
                (rows+[{"id":"extra","text":"X"}],"different",{"extra_positions":[3]}),
                ([], "different",{"missing_positions":[0,1,2]}),
                ([*rows,rows[0]],"unavailable",{}),
                ([dict(rows[0],text=False),*rows[1:]],"unavailable",{}),
                ([rows[0],dict(rows[1],text=""),rows[2]],"different",{"changed_positions":[1]}),
            ]
            for observed,status,detail in variants:
                with self.subTest(status=status,detail=detail):
                    write(output,observed)
                    snapshot=output.read_bytes()
                    report=review(source,output,pin)
                    self.assertEqual(report["status"],status)
                    for key,value in detail.items():
                        self.assertEqual(report[key],value)
                    self.assertEqual(snapshot,output.read_bytes())
                    self.assertEqual(pin,hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(review(source,output,"0"*64),{"status":"unavailable"})
            write(output,rows)
            for patch in ({"pattern":""},{"count":False},{"rows":[]},{"pattern":"é"},{"replacement":"x"*10000,"count":-1,"rows":[{"id":"many","text":"a"*10000}]}):
                write(source,dict(plan,**patch))
                self.assertEqual(review(source,output,hashlib.sha256(source.read_bytes()).hexdigest()),{"status":"unavailable"})

    def test_finite_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            source,output=Path(tmp)/"source.json",Path(tmp)/"observed.json"
            rows=[{"id":"first","text":"AAaa"},{"id":"second","text":None}]
            plan={"pattern":"a","replacement":"!","count":2,"case":False,"rows":rows}
            source.write_text(json.dumps(plan),encoding="utf-8")
            pin=hashlib.sha256(source.read_bytes()).hexdigest()
            output.write_text(json.dumps([dict(rows[0],text="!!aa"),rows[1]]),encoding="utf-8")
            self.assertEqual(review(source,output,pin)["status"],"match")
            output.write_text(json.dumps([dict(rows[0],text="!!!!"),rows[1]]),encoding="utf-8")
            self.assertEqual(review(source,output,pin)["changed_positions"],[0])


if __name__ == "__main__":
    unittest.main()
