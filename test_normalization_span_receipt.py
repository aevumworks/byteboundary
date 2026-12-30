import itertools,unittest,unicodedata
from normalization_span_receipt import locate
from normalization_span_replay import CASES

class NormalizeSpans(unittest.TestCase):
    def oracle(self,s,q,form):
        n=lambda v:unicodedata.normalize(form,v);needle=n(q);whole=n(s);out=[]
        for i in range(len(s)):
            for j in range(i+1,len(s)+1):
                if n(s[i:j])==needle and n(s[:i])+needle+n(s[j:])==whole:out.append([len(s[:i].encode()),len(s[:j].encode())])
        return sorted(out)
    def test_native_known_edges(self):
        for _,s,q in CASES:
            for form in ('NFC','NFKC'):
                self.assertEqual(sorted(locate(s.encode(),q.encode(),form)['spans']),self.oracle(s,q,form))
        self.assertEqual(locate('ﬃ'.encode(),b'fi','NFKC')['unmapped_hits'],1)
        self.assertEqual(locate('a\u0315\u0300'.encode(),'à'.encode(),'NFC')['unmapped_hits'],1)
    def test_all_small_strings_and_queries(self):
        alphabet=('e','\u0301','\u0315','\u0300','ﬃ','f','i','é','🦤')
        for length in range(4):
            for chars in itertools.product(alphabet,repeat=length):
                s=''.join(chars)
                for q in ('e','é','fi','ffi','\u0315','🦤'):
                    for form in ('NFC','NFKC'):
                        self.assertEqual(sorted(locate(s.encode(),q.encode(),form)['spans']),self.oracle(s,q,form))
    def test_invalid(self):
        for x,y in ((b'\xff',b'a'),(b'a',b''),(b'a'*1025,b'a')):
            with self.assertRaises(ValueError):locate(x,y,'NFC')
        with self.assertRaises(ValueError):locate(b'a',b'a','NFD')

    def test_large_sparse_dense_and_unmapped_controls(self):
        self.assertEqual(locate(b'a'*1024,b'Z','NFC')['spans'],[])
        sparse=('a'*511+'ﬃ'+'b'*512).encode()
        self.assertEqual(locate(sparse,b'ffi','NFKC')['spans'],[[511,514]])
        dense=locate(b'a'*1024,b'aa','NFC')
        self.assertEqual(dense['spans'],[[i,i+2] for i in range(1023)])
        marks=locate(('a\u0315\u0300'*341).encode(),'à'.encode(),'NFC')
        self.assertEqual((marks['normalized_hits'],marks['unmapped_hits'],marks['spans']),(341,341,[]))
        astral=locate(('🦤'*1023+'e').encode(),b'e','NFC')
        self.assertEqual(astral['spans'],[[4092,4093]])

    def test_absent_query_does_not_normalize_all_prefixes(self):
        from unittest.mock import patch
        normalize=unicodedata.normalize
        with patch.object(unicodedata,'normalize',wraps=normalize) as wrapped:
            report=locate(b'a'*1024,b'Z','NFC')
            self.assertEqual(report['normalized_hits'],0)
            self.assertEqual(wrapped.call_count,2)


    def test_ascii_direct_spans_with_normalized_nonascii_queries(self):
        from unittest.mock import patch
        for source in (b'', b'aaa', b'A A A', b'ffi ffi', b'\x00a\r\na\t'):
            for query in ('a','aa','Ａ','A','ﬃ','fi','é','\x00','\r\n'):
                for form in ('NFC','NFKC'):
                    with self.subTest(source=source,query=query,form=form):
                        expected = self.oracle(source.decode(),query,form)
                        actual = locate(source,query.encode(),form)
                        self.assertEqual(actual['spans'],expected)
                        self.assertEqual(actual['normalized_hits'],len(expected))
                        self.assertEqual(actual['unmapped_hits'],0)
        # Dense overlapping hits should not renormalize each cut/middle.
        with patch.object(unicodedata,'normalize',wraps=unicodedata.normalize) as calls:
            r=locate(b'a'*1024,'ａａ'.encode(),'NFKC')
        self.assertEqual(r['spans'],[[i,i+2] for i in range(1023)])
        self.assertEqual(calls.call_count,2)
