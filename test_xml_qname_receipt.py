import unittest
from xml.parsers import expat
from xml_qname_receipt import compare, inventory
from xml_qname_replay import replay, ORIGINAL

class QNameReceiptTests(unittest.TestCase):
    def test_native_canonicalization_matrix(self):
        r=replay()
        self.assertTrue(all(v["xml_parse_ok"] for v in r.values()))
        self.assertEqual([v["status"] for v in r.values()],
                         ["same","unbound_prefix","unbound_prefix","same","same","changed"])
        self.assertEqual([v["qname_receipt_matches"] for v in r.values()],
                         [True,False,False,True,True,False])

    def test_scoped_rebinding_default_namespace(self):
        source=b'<r:root xmlns:r="urn:doc" xmlns="urn:a" xmlns:t="urn:a" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><r:x xsi:type="Item"/><r:x xmlns:t="urn:b" xsi:type="t:Item"/><r:x xsi:type="t:Item"/></r:root>'
        renamed=source.replace(b'xmlns:t=',b'xmlns:z=').replace(b't:Item',b'z:Item')
        self.assertTrue(compare(source,renamed)["matches"])
        changed=source.replace(b'xmlns:t="urn:b"',b'xmlns:t="urn:a"')
        self.assertEqual([r["status"] for r in compare(source,changed)["rows"]],
                         ["same","changed","same"])
        moved=source.replace(b'<r:x xsi:type="Item"/>',b'<r:y xsi:type="Item"/>')
        r=compare(source,moved)
        self.assertFalse(r["row_comparison_available"]);self.assertEqual(r["rows"],[])
        self.assertFalse(r["matches"])

    def test_missing_unbound_and_dtd_refusal(self):
        missing=ORIGINAL.replace(b' xsi:type="t:Item"',b'')
        self.assertEqual(compare(ORIGINAL,missing)["rows"][0]["status"],"missing")
        for bad in (b'<!DOCTYPE root [<!ENTITY x "text">]><root>&x;</root>',
                    b'<?xml version="1.0" encoding="ISO-8859-1"?><root/>',
                    b'<root>',b'<root>'+b'<x>'*65+b'</x>'*65+b'</root>'):
            with self.subTest(bad=bad[:50]),self.assertRaises((ValueError,expat.ExpatError)):
                inventory(bad)
        with self.assertRaises(ValueError):compare(missing,ORIGINAL)
        invalid=ORIGINAL.replace(b't:Item',b't:bad name')
        self.assertEqual(compare(ORIGINAL,invalid)["rows"][0]["status"],"unsupported_lexical")
