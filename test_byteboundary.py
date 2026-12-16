"""Regression tests with hand-counted decodable boundary sets."""
import unittest
from pathlib import Path

from byteboundary import partitions, scan


class BoundaryTests(unittest.TestCase):
    def assert_counts(self, report, total, independent=0, stream=0, no_eof=0):
        self.assertEqual(report["partitions"], total)
        self.assertEqual(sum(report["disjoint_masks"].values()), total)
        for name, errors in (("independent", independent), ("stream", stream),
                             ("stream_without_eof", no_eof)):
            result = report["outcomes"][name]
            self.assertEqual(result["mismatches"], errors, name)
            self.assertEqual(result["matches"], total - errors, name)
            self.assertEqual(result["first_mismatch"] is None, errors == 0, name)

    def test_all_cut_sets_once_including_empty(self):
        for n in range(8):
            for limit in (1, 2, 3):
                with self.subTest(n=n, limit=limit):
                    # Independent oracle: set a bit for each internal gap.
                    expected = []
                    for mask in range(1 << max(0, n - 1)):
                        cuts = tuple(i for i in range(1, n) if mask & (1 << (i - 1)))
                        if len(cuts) < limit:
                            expected.append(cuts)
                    self.assertCountEqual(partitions(n, limit), expected)

    def test_ascii_and_empty_are_controls(self):
        self.assert_counts(scan(b"", max_parts=3), 1)
        self.assert_counts(scan(b"A\r\nB", max_parts=3), 7)
        self.assert_counts(scan("漢".encode(), max_parts=1), 1)

    def test_readme_sample(self):
        data = (Path(__file__).parent / "examples" / "utf8.txt").read_bytes()
        self.assertEqual(data, bytes.fromhex("41 e9 b9 88 f0 9f a6 a4 42"))
        report = scan(data, max_parts=3)
        self.assert_counts(report, 37, independent=30)
        first = report["outcomes"]["independent"]["first_mismatch"]
        self.assertEqual(tuple(first["cuts"]), (2,))

    def test_valid_multibyte_inputs(self):
        # Per-codepoint byte widths: [1,3,4,1], [2,4,2], [1,2,4,1].
        # UTF-16LE: cutting between the two surrogate code units also fails.
        for enc, text, total, broken in (
            ("utf-8", "A€🙂Z", 9, 5),
            ("utf-16-le", "A😀B", 8, 5),
            ("gb18030", "A中😀Z", 8, 4),
        ):
            for policy in ("replace", "strict", "ignore"):
                with self.subTest(enc=enc, policy=policy):
                    report = scan(text.encode(enc), enc, policy)
                    self.assertEqual(report["whole"], {"status": "text", "text": text})
                    self.assert_counts(report, total, independent=broken)

    def test_three_chunks_and_literal_replacement_character(self):
        # Five bytes, four gaps: 1+4+6 choices. Only the two gaps
        # around the literal U+FFFD can be used without changing text.
        report = scan("X\ufffdY".encode(), max_parts=3)
        self.assert_counts(report, 11, independent=7)
        first = report["outcomes"]["independent"]["first_mismatch"]
        self.assertEqual(tuple(first["cuts"]), (2,))
        self.assertEqual(first["observed"]["text"], "X\ufffd\ufffd\ufffdY")
        self.assertEqual(first["difference"]["codepoint_offset"], 2)

    def test_strict_rejects_regardless_of_local_offset_or_reason(self):
        # A split in € triggers an earlier, different error than trailing FF.
        report = scan("€".encode() + b"xy\xff", errors="strict", max_parts=3)
        self.assertEqual(report["whole"], {"status": "decode_error"})
        self.assert_counts(report, 16)

    def test_truncation_requires_finalization_even_without_splits(self):
        raw = b"hi\xe2\x82"
        strict = scan(raw, errors="strict")
        self.assert_counts(strict, 4, no_eof=4)
        first = strict["outcomes"]["stream_without_eof"]["first_mismatch"]
        self.assertEqual(tuple(first["cuts"]), ())
        self.assertEqual(first["observed"], {"status": "text", "text": "hi"})
        self.assertIsNone(first["difference"])
        replaced = scan(raw)
        self.assertEqual(replaced["whole"]["text"], "hi\ufffd")
        self.assert_counts(replaced, 4, independent=1, no_eof=4)
        self.assertEqual(replaced["disjoint_masks"],
                         {"stream_without_eof": 3, "independent+stream_without_eof": 1})
        self.assert_counts(scan(raw, errors="ignore"), 4)

    def test_bom_inside_stream_is_data(self):
        raw = "A\ufeffB".encode("utf-8-sig")
        report = scan(raw, encoding="utf-8-sig", errors="strict")
        self.assertEqual(report["whole"]["text"], "A\ufeffB")
        # Four interior BOM-byte cuts fail; cutting before the second BOM
        # silently discards the literal character on independent decoding.
        self.assert_counts(report, 8, independent=5)

    def test_invalid_requests_and_work_limits(self):
        for ptr in (True, 0, 4):
            with self.assertRaises(ValueError):
                list(partitions(4, ptr))
            with self.assertRaises(ValueError):
                scan(b"a", max_parts=ptr)
        for kwargs in ({"errors": "custom"}, {"encoding": "utf-7"}):
            with self.assertRaises(ValueError):
                scan(b"a", **kwargs)
        with self.assertRaisesRegex(ValueError, "budget"):
            scan(b"a" * 1024, max_parts=3)
        with self.assertRaisesRegex(ValueError, "budget"):
            scan(b"a" * 7000, max_parts=2)


if __name__ == "__main__":
    unittest.main()
