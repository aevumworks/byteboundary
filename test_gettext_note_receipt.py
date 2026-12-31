import unittest
from gettext_note_receipt import review

def row(ids,ctx,notes):return dict(ids=ids,context=ctx,auto_comments=notes)

class Notes(unittest.TestCase):
    def test_context_not_just_msgid(self):
        a=[row(["Open"],"verb",["Translators: command"]),row(["Open"],"adjective",["Translators: state"])]
        self.assertTrue(review(a,a[::-1])["matched"])
        b=[row(["Open"],"verb",["Translators: state"]),row(["Open"],"adjective",["Translators: command"])]
        self.assertEqual(len(review(a,b)["changed_notes"]),2)
    def test_exact_identity_and_missing(self):
        a=[row(["item","items"],None,["Translators: café"])]
        b=[row(["item","items"],None,["café"])]
        self.assertFalse(review(a,b)["matched"])
        self.assertFalse(review(a,[])["matched"])
        self.assertFalse(review(a,[row(["item","items"],None,["Translators: café"])])["matched"])
    def test_duplicate_and_type(self):
        a=row(["x"],None,[])
        with self.assertRaises(ValueError):review([a,a],[])
        with self.assertRaises(ValueError):review([row(["x"],None,[1])],[])
