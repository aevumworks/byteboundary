import itertools
import unittest
import unicodedata as ud
from stream_decompose import CarryBudgetExceeded,DecompositionStream


class StreamingDecompositionTests(unittest.TestCase):
    def test_all_partitions_of_small_cases(self):
        samples=("\u0301\u0323a\u0301\u0300", "é\u0323가각", "ﬃ\u0301\u0323",
                 "A\u034F\u0323\u0301😀", "")
        for source,form in itertools.product(samples,("NFD","NFKD")):
            for bits in itertools.product((False,True),repeat=max(0,len(source)-1)):
                cuts=[0]+[i for i,b in enumerate(bits,1) if b]+[len(source)]
                stream=DecompositionStream(form,32)
                output="".join(stream.feed(source[a:b]) for a,b in zip(cuts,cuts[1:]))+stream.finish()
                self.assertEqual(output,ud.normalize(form,source))
    def test_stable_equal_classes_and_late_lower_mark(self):
        source="a"+"\u0301\u0300"*2048+"\u0323"
        stream=DecompositionStream("NFD",4097)
        self.assertEqual(stream.feed(source[:-1]),"a")
        self.assertEqual(stream.feed(source[-1:])+stream.finish(),ud.normalize("NFD",source)[1:])
        self.assertEqual(stream.max_pending,4097)
        limited=DecompositionStream("NFD",4096)
        self.assertEqual(limited.feed(source[:-1]),"a")
        with self.assertRaises(CarryBudgetExceeded):limited.feed(source[-1:])
        with self.assertRaises(ValueError):limited.finish()
        with self.assertRaises(ValueError):limited.feed("end")
    def test_decomposition_budget_applies_after_expansion(self):
        for form in ("NFD","NFKD"):
            limited=DecompositionStream(form,0)
            with self.assertRaises(CarryBudgetExceeded):limited.feed("é")
        stream=DecompositionStream()
        with self.assertRaises(ValueError):stream.feed("\ud800")
        with self.assertRaises(ValueError):stream.finish()
        for form in ("NFC","NFKC"):
            with self.assertRaises(ValueError):DecompositionStream(form)

    def test_ascii_runs_flush_once_and_keep_carry_budget(self):
        ascii_text="".join(map(chr,range(128)))*20
        for form in ("NFD","NFKD"):
            st=DecompositionStream(form,3)
            self.assertEqual(st.feed("\u0301\u0323"),"")
            self.assertEqual(st.feed(""),"")
            self.assertEqual(st.feed(ascii_text),ud.normalize(form,"\u0301\u0323")+ascii_text)
            self.assertEqual(st.max_pending,2)
            mixed=ascii_text+"é\u0323"+ascii_text+"ﬃ\u0301"
            result=st.feed(mixed)+st.finish()
            self.assertEqual(result,ud.normalize(form,mixed))
            limited=DecompositionStream(form,1)
            with self.assertRaises(CarryBudgetExceeded):
                limited.feed(ascii_text+"é\u0323"+ascii_text)
            with self.assertRaises(ValueError):limited.finish()
            surrogate=DecompositionStream(form)
            with self.assertRaises(ValueError):surrogate.feed(ascii_text+"\ud800"+ascii_text)
            with self.assertRaises(ValueError):surrogate.feed(ascii_text)


if __name__=="__main__":unittest.main()
