import html
import itertools
import unittest

from stream_html_refs import ReferenceDecoder, reference_replay


def stream(pieces):
    d=ReferenceDecoder()
    return "".join(d.write(p) for p in pieces)+d.finish()


class ReferenceDecoderTest(unittest.TestCase):
    def test_all_native_named_reference_cuts(self):
        report=reference_replay()
        self.assertGreater(report["named_references"],2000)
        self.assertGreater(report["two_chunk_partitions"],16000)
        self.assertEqual(report["strict_stream_wrong"],0)
        self.assertEqual(report["independent_unescape_wrong"],report["two_chunk_partitions"])

    def test_mixed_and_numeric_all_small_partitions(self):
        cases=["鹈鹕 &notin; 🚲", "&amp;lt;", "A&#x1F680;B",
               "&#128;&#0;", "&NotEqualTilde;", "&amp;&lt;&gt;", "plain ; text"]
        total=0
        for raw in cases:
            for count in (0,1,2):
                for cuts in itertools.combinations(range(1,len(raw)),count):
                    bounds=(0,*cuts,len(raw))
                    pieces=[raw[a:b] for a,b in zip(bounds,bounds[1:])]
                    self.assertEqual(stream(["",*pieces,""]),html.unescape(raw))
                    total+=1
        self.assertGreater(total,100)
        self.assertEqual(stream(["&amp;","lt;"]),"&lt;")

    def test_reject_unsupported_incomplete_and_never_resume_failed(self):
        bad=["&not", "&notit;", "&unknown;", "bare & text", "&&amp;",
             "&#;", "&#x;", "&#123456789;", "&#x000000000;", "&"+"z"*32+";"]
        for raw in bad:
            for cut in range(len(raw)+1):
                d=ReferenceDecoder()
                with self.assertRaises(ValueError):
                    d.write(raw[:cut]);d.write(raw[cut:]);d.finish()
                with self.assertRaises(ValueError):d.write("safe")
        d=ReferenceDecoder();self.assertEqual(d.write("plain"),"plain")
        self.assertEqual(d.finish(),"")
        with self.assertRaises(ValueError):d.finish()


if __name__=="__main__":
    unittest.main()
