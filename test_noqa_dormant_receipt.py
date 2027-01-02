import unittest
from noqa_dormant_receipt import review,protected
class TestDormant(unittest.TestCase):
    def test_actual_nested_not_string_or_active(self):
        raw=b'# import os  # noqa: F401\nimport sys # noqa: F401\ns = "# import os # noqa: F401"\n'
        self.assertEqual(sum(protected(raw,["F401"]).values()),1)
        self.assertFalse(review(raw,raw.replace(b'# import os  # noqa: F401',b'# import os'),["F401"])["matched"])
        self.assertTrue(review(raw,raw.replace(b'import sys # noqa: F401',b'import sys'),["F401"])["matched"])
    def test_count_and_explicit_selection(self):
        a=b'# import os # noqa: F401\n';self.assertFalse(review(a+a,a,["F401"])["matched"])
        self.assertTrue(review(a,b'# import os\n',["BLE001"])["matched"])
    def test_no_whole_comment_directive(self):
        self.assertEqual(sum(protected(b'# noqa: F401\n',["F401"]).values()),0)
