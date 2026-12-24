import io
import itertools
import unittest

from byteboundary import scan
from utf8_cut_count import count_stream


class CountTests(unittest.TestCase):
    def test_exhaustive_actual_decoders(self):
        alphabet = ("A", "é", "鹈", "🦤", "\ufffd", "\ufeff")
        for size in range(3):
            for chars in itertools.product(alphabet, repeat=size):
                raw = "".join(chars).encode("utf-8")
                for max_parts in (1, 2, 3):
                    calculated = count_stream(io.BytesIO(raw), max_parts, read_size=1)
                    for policy in ("strict", "replace", "ignore"):
                        measured = scan(raw, errors=policy, max_parts=max_parts)
                        self.assertEqual(calculated["partitions"], measured["partitions"])
                        self.assertEqual(calculated["independent_matching_partitions"],
                                         measured["outcomes"]["independent"]["matches"])

    def test_arbitrarily_split_input_read(self):
        raw = ("A鹈🦤B\ufffd\ufeff" * 101).encode()
        reference = count_stream(io.BytesIO(raw))
        for read_size in (1, 2, 3, 7, 13, 128):
            self.assertEqual(count_stream(io.BytesIO(raw), read_size=read_size), reference)

    def test_incomplete_or_malformed_input_rejected(self):
        for raw in (b"A\xe4\xb8", b"A\xff", b"\xc0\x80"):
            with self.assertRaises(UnicodeDecodeError):
                count_stream(io.BytesIO(raw), read_size=1)

    def test_large_analytic_count(self):
        raw = b"A" * 1000000
        result = count_stream(io.BytesIO(raw))
        self.assertEqual(result["partitions"], 499999500001)
        self.assertEqual(result["independent_mismatching_partitions"], 0)
        self.assertEqual(result["enumerated_partitions"], 0)

    def test_invalid_arguments(self):
        for value in (True, 0, 4, None):
            with self.assertRaises(ValueError):
                count_stream(io.BytesIO(b""), value)
        with self.assertRaises(ValueError):
            count_stream(io.BytesIO(b""), read_size=0)
