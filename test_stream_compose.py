import itertools
import random
import unicodedata as ud
import unittest

from stream_compose import CompositionStream, CarryBudgetExceeded


class CompositionStreamTests(unittest.TestCase):
    def test_every_partition_of_short_cases(self):
        # Leading marks, combining order, Hangul starters, compatibility,
        # class-zero composition and supplementary scalar boundaries.
        samples=("","\u0301\u0323a\u0301","é\u0323가각","ﬃ\u0301\u0323",
                 "\u1100\u1161\u11a8a","\u09c7\u09be","\u0b47\u0b3e",
                 "A\u034F\u0323\u0301😀")
        for text,form in itertools.product(samples,("NFC","NFKC")):
            for bits in itertools.product((False,True),repeat=max(0,len(text)-1)):
                cuts=[0]+[i for i,b in enumerate(bits,1) if b]+[len(text)]
                stream=CompositionStream(form,64)
                actual="".join(stream.feed(text[a:b]) for a,b in zip(cuts,cuts[1:]))+stream.finish()
                self.assertEqual(actual,ud.normalize(form,text),(text,form,cuts))
    def test_hangul_budget_and_provisional_output(self):
        text="\u1100\u1161\u11a8"
        stream=CompositionStream("NFC",3)
        self.assertEqual(stream.feed(text[:2]),"")
        self.assertEqual(stream.feed(text[2:]),"")
        self.assertEqual(stream.finish(),ud.normalize("NFC",text))
        self.assertEqual(stream.max_pending,3)
        limited=CompositionStream("NFC",2)
        limited.feed(text[:2])
        with self.assertRaises(CarryBudgetExceeded):limited.feed(text[2:])
        with self.assertRaises(ValueError):limited.finish()
        with self.assertRaises(ValueError):limited.feed("end")
    def test_late_lower_class_and_failure(self):
        text="a"+"\u0301"*4096+"\u0323"
        stream=CompositionStream("NFC",4098)
        self.assertEqual(stream.feed(text[:-1]),"")
        self.assertEqual(stream.feed(text[-1:])+stream.finish(),ud.normalize("NFC",text))
        stream=CompositionStream("NFC",4097)
        stream.feed(text[:-1])
        with self.assertRaises(CarryBudgetExceeded):stream.feed(text[-1:])
        for form in ("NFC","NFKC"):
            s=CompositionStream(form)
            with self.assertRaises(ValueError):s.feed("\ud800")
            with self.assertRaises(ValueError):s.finish()
        with self.assertRaises(ValueError):CompositionStream("NFD")

    def test_seeded_mixed_script_chunks(self):
        rng=random.Random(15)
        alphabet=list("Aéﬃ가각"+"\u0300\u0301\u0323\u034f\u1100\u1161\u11a8\u09c7\u09be\u0b47\u0b3e😀")
        for form in ("NFC","NFKC"):
            for _ in range(2000):
                text="".join(rng.choices(alphabet,k=rng.randrange(0,100)))
                stream=CompositionStream(form,1000);parts=[];i=0
                while i<len(text):
                    end=i+rng.randrange(1,10)
                    parts.append(stream.feed(text[i:end]))
                    i=end
                self.assertEqual("".join(parts)+stream.finish(),ud.normalize(form,text))
