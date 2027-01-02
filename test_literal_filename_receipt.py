import unittest
from literal_filename_receipt import review
class LiteralTest(unittest.TestCase):
 def test_exact_not_casefold(self):
  plan={"literal":"ǅ","paths":["./Ǆ.txt","./ǅ.txt","./ǆ.txt","./other/ǅ.txt"]}
  self.assertTrue(review(plan,"./ǅ.txt\0./other/ǅ.txt\0".encode())["matched"])
  self.assertEqual(review(plan,"./ǅ.txt\0./ǆ.txt\0".encode())["unexpected"],["./ǆ.txt"])
 def test_no_path_prefix_match_or_normalization(self):
  self.assertTrue(review({"literal":"é","paths":["./é/none","./é.txt"]},b"")["matched"])
 def test_bad_evidence(self):
  plan={"literal":"a","paths":["./a"]}
  for raw in (b"./a",b"./a\0./a\0",b"./../a\0",b"\xff\0"):
   with self.assertRaises(ValueError):review(plan,raw)
