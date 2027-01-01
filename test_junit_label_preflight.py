import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from junit_label_preflight import inspect,xml10

class LabelTests(unittest.TestCase):
    def test_xml_characters_and_unicode(self):
        a=inspect(["订单状态","normal<&\"","tabs\tnew\nline","A\x07B","A\x1bB","A\ufffeB","A\ud800B"])
        self.assertEqual([r["xml10_character_valid"] for r in a["rows"]],[True,True,True,False,False,False,False])
        self.assertEqual(a["rows"][2]["xml_whitespace_count"],2)
        self.assertEqual(a["rows"][3]["invalid"],[{"index":1,"codepoint":"U+0007"}])
        self.assertTrue(xml10("🙂"))
    def test_replacement_collision_distinct_labels(self):
        r=inspect(["A\x07B","A#x07B","A\x07B"])
        self.assertEqual(r["replacement_collision_indices"],[[1,2,3]])
        self.assertFalse(r["safe_literal_replacement_available"])
        self.assertTrue(inspect(["A\x07B","A\x07B"])["safe_literal_replacement_available"])
    def test_actual_cli_and_private_default(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"labels.json");raw=json.dumps(["private-synthetic\x07"]).encode();p.write_bytes(raw)
            command=[sys.executable,"-S","-B",str(Path(__file__).with_name("junit_label_preflight.py")),str(p)]
            r=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(r.returncode,1);self.assertNotIn("private-synthetic",r.stdout)
            r=subprocess.run(command+["--suggest"],capture_output=True,text=True)
            self.assertEqual(json.loads(r.stdout)["suggested_labels"],["private-synthetic#x07"])
            self.assertEqual(p.read_bytes(),raw)
    def test_actual_native_captures(self):
        for version in ("842","920"):
            r=json.loads(Path(__file__).with_name("junit-label-"+version+"-observed.json").read_text())
            self.assertEqual(len(r),40);self.assertEqual(sum(not x["parsed"] for x in r),12)
            self.assertTrue(all(x["literal_label_preserved"] for x in r if x["label"].startswith("escaped_")))
if __name__=="__main__":unittest.main()
