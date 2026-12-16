"""Check output boundaries using the actual local-file command."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


CLI = Path(__file__).with_name("byteboundary.py")
FILE_NAME = "private filename 1f238_资料.txt"
MARKER = "private-text-2c93"


class SummaryCliTests(unittest.TestCase):
    def run_cli(self, path, *args):
        return subprocess.run(
            [sys.executable, "-B", str(CLI), "--file", str(path), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )

    def report(self, path, *args):
        result = self.run_cli(path, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout), result.stdout

    def assert_summary(self, summary, stdout, path, data, full):
        self.assertEqual(set(summary), {
            "summary", "encoding", "errors", "bytes", "max_parts",
            "partitions", "whole", "outcomes", "disjoint_masks",
        })
        self.assertTrue(summary["summary"])
        for field in ("encoding", "errors", "bytes", "max_parts", "partitions",
                      "disjoint_masks"):
            self.assertEqual(summary[field], full[field])
        self.assertEqual(summary["whole"], {"status": full["whole"]["status"]})
        self.assertEqual(summary["outcomes"].keys(), full["outcomes"].keys())
        for mode, result in full["outcomes"].items():
            first = result["first_mismatch"]
            self.assertEqual(summary["outcomes"][mode], {
                "matches": result["matches"],
                "mismatches": result["mismatches"],
                "first_mismatch": None if first is None else {
                    "cuts": first["cuts"], "observed": {"status": first["observed"]["status"]}
                },
            })
        for needle in (MARKER, str(path), "private filename 1f238", "sha256",
                       sha256(data).hexdigest(), data.hex(), "U+", "can't decode",
                       "unexpected end of data"):
            self.assertNotIn(needle, stdout)

    def test_file_summary_omits_text_hash_and_first_difference_characters(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / FILE_NAME
            data = (MARKER + "鹈🦤").encode("utf-8")
            path.write_bytes(data)
            full, _ = self.report(path)
            summary, stdout = self.report(path, "--summary")
            self.assertEqual(full["whole"]["text"], MARKER + "鹈🦤")
            self.assertEqual(full["sha256"], sha256(data).hexdigest())
            self.assertEqual(full["outcomes"]["independent"]["mismatches"], 5)
            self.assertEqual(full["outcomes"]["independent"]["first_mismatch"]
                                 ["difference"]["whole"], "U+9E48")
            self.assert_summary(summary, stdout, path, data, full)

    def test_strict_incomplete_tail_keeps_status_and_counts_not_partial_text(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / FILE_NAME
            data = MARKER.encode("ascii") + b"\xe4\xb8"
            path.write_bytes(data)
            full, _ = self.report(path, "--errors", "strict")
            summary, stdout = self.report(path, "--errors", "strict", "--summary")
            self.assertEqual(full["whole"], {"status": "decode_error"})
            broken = full["outcomes"]["stream_without_eof"]
            self.assertEqual(broken["mismatches"], len(data))
            self.assertEqual(broken["first_mismatch"]["observed"]["text"], MARKER)
            self.assert_summary(summary, stdout, path, data, full)

    def test_summary_file_error_does_not_show_source_path(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / FILE_NAME
            full = self.run_cli(path)
            summary = self.run_cli(path, "--summary")
            self.assertNotEqual(full.returncode, 0)
            self.assertIn("private filename 1f238", full.stderr)
            self.assertEqual(summary.returncode, 2)
            self.assertEqual(summary.stdout, "")
            self.assertIn("could not read input file", summary.stderr)
            self.assertNotIn("private filename 1f238", summary.stderr)
            self.assertNotIn(str(path), summary.stderr)
