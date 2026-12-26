import gzip
import hashlib
import unittest
from gzip_boundary_audit import receipt, replay


class GzipReceiptTest(unittest.TestCase):
    def setUp(self):
        self.payload = "测试🚲\n".encode() * 100
        self.raw = gzip.compress(self.payload, mtime=0)

    def test_actual_truncated_native_replay(self):
        report = replay()
        self.assertGreaterEqual(len(report["full_payload_without_eof_offsets"]), 8)
        self.assertEqual(report["strict_truncated_accepted"], 0)

    def test_every_split_and_truncation(self):
        expected = hashlib.sha256(self.payload).hexdigest()
        for end in range(len(self.raw)+1):
            self.assertEqual(receipt([self.raw[:end], b"", self.raw[end:]])["sha256"], expected)
            if end < len(self.raw):
                for cut in range(end+1):
                    with self.assertRaises(ValueError):
                        receipt([self.raw[:cut], self.raw[cut:end]])

    def test_bad_trailer_and_extra_members(self):
        corruptions = []
        for pos in range(len(self.raw)-8, len(self.raw)):
            mutant = bytearray(self.raw)
            mutant[pos] ^= 1
            corruptions.append(bytes(mutant))
        for invalid in [*corruptions, self.raw+b"\0", self.raw+self.raw]:
            for cut in range(len(invalid)+1):
                with self.assertRaises(ValueError):
                    receipt([invalid[:cut], invalid[cut:]])

    def test_budgets_and_empty_member(self):
        self.assertEqual(receipt([self.raw], max_input=len(self.raw),
                                 max_output=len(self.payload))["decoded_bytes"], len(self.payload))
        for kwargs in ({"max_input":len(self.raw)-1}, {"max_output":len(self.payload)-1}):
            with self.assertRaises(ValueError):
                receipt([self.raw], **kwargs)
        self.assertEqual(receipt([gzip.compress(b"",mtime=0)],max_output=0)["decoded_bytes"],0)
        with self.assertRaises(ValueError):
            receipt([b""])


if __name__ == "__main__":
    unittest.main()
