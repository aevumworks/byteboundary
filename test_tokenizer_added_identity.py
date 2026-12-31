import json
from pathlib import Path
import unittest


class TokenIdentityEvidenceTests(unittest.TestCase):
    def test_archived_declarations_and_exact_token_ids(self):
        root=Path(__file__).parent
        for version,tag in (("0.23.3","0233"),("1.0.1","101")):
            data=json.loads((root/f"tokenizer-added-identity-{tag}.json").read_bytes())
            self.assertEqual(data["tokenizers"],version)
            self.assertEqual(len(data["rows"]),24)
            for row in data["rows"]:
                self.assertTrue(row["declarations_match"])
                self.assertTrue(row["tail_match"])
                self.assertEqual(row["before"][2:4],[[5],[6]])
                self.assertEqual(row["after"][2:4],[[5],[6]])
                self.assertEqual(row["encoding_match"],row["before"]==row["after"])

    def test_fresh_process_evidence(self):
        root=Path(__file__).parent
        for tag in ("0233","101"):
            d=json.loads((root/f"tokenizer-added-trials-{tag}.json").read_bytes())
            self.assertEqual(d["cases"],288)
            self.assertEqual(d["declared_roster_matches"],288)
            self.assertEqual(d["unaffected_tail_matches"],288)
            self.assertEqual(sum(d["per_process_matches"]),d["roundtrip_matches"])
            self.assertEqual(len(d["collision_pairs"]),6)
            self.assertTrue(all(sum(x.values())==12 for x in d["collision_pairs"].values()))
            mismatches=sum(x.get("3->4",0)+x.get("4->3",0) for x in d["collision_pairs"].values())
            self.assertEqual(mismatches,288-d["roundtrip_matches"])
            if tag=="101":
                self.assertEqual(d["roundtrip_matches"],288)
            else:
                self.assertGreater(mismatches,0)


if __name__=="__main__":
    unittest.main()
