import json,unittest
from pathlib import Path
from terminal_heading_receipt import width,fitted,receipt

class HeadingTests(unittest.TestCase):
    def test_columns_and_sgr(self):
        for columns in (60,80,120):
            for title in ("test_abcd","test_订单状态","test_東京","test_한글","test_a測b"):
                line=fitted(title,columns)
                self.assertEqual(receipt(line,title,columns)["actual_columns"],columns)
                self.assertEqual(width("\x1b[31m"+line+"\x1b[0m"),columns)
        self.assertEqual(width("订单"),4)
    def test_reject_unsupported(self):
        for raw in ("abc\t","a\u0301","a\x1b[2J","①","🙂"):
            with self.assertRaises(ValueError):width(raw)
        with self.assertRaises(ValueError):fitted("订单状态",8)
        with self.assertRaises(ValueError):receipt("__ wrong __","other",80)
    def test_native_observed(self):
        for version in ("842","920"):
            rows=json.loads(Path(__file__).with_name("terminal-heading-"+version+"-observed.json").read_text())
            self.assertEqual(len(rows),30);self.assertEqual(sum(not r["matched"] for r in rows),24)
            self.assertEqual(max(r["overflow"] for r in rows),4)
if __name__=="__main__":unittest.main()
