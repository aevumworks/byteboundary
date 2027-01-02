import unittest
from inline_code_spacing import review, fixture, SPACES


class SpacingTests(unittest.TestCase):
    def test_exact_per_group(self):
        expected=[(n+1)*u for u in (4.7,5.5,6.3,3.8) for n in SPACES]
        self.assertTrue(review(expected)["matched"])
        wrong=expected[:]
        for start in (4,8):
            wrong[start+1:start+4]=[wrong[start]]*3
        r=review(wrong)
        self.assertEqual(sum(not x["matched"] for x in r["rows"]),6)
        self.assertFalse(r["matched"])

    def test_roster_rejected(self):
        for values in ([1]*15,[1]*17,[0]+[1]*15,[float("nan")]+[1]*15):
            with self.assertRaises(ValueError):review(values)
        self.assertEqual(len(fixture().strip().split("\n\n")),16)


if __name__=="__main__":unittest.main()
