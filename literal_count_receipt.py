"""Check literal non-overlapping match counts against explicit Unicode/byte semantics."""
import argparse
import hashlib
import json
from pathlib import Path

MAX_BYTES = 4 * 1024 * 1024


def read_json(path, pin=None):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    with path.open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds receipt budget")
    digest = hashlib.sha256(raw).hexdigest()
    if pin is not None and digest != pin:
        raise ValueError("source digest mismatch")
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique), digest


def _utf8_length(value):
    """Validate strict UTF-8 scalars and count bytes in bounded scratch."""
    if value.isascii():
        return len(value)
    return sum(len(value[i:i+16384].encode("utf-8","strict"))
               for i in range(0,len(value),16384))


def exact_counts(source):
    if not isinstance(source, dict) or set(source) != {"unit", "pattern", "rows"}:
        raise ValueError("invalid source")
    unit, pattern, rows = source["unit"], source["pattern"], source["rows"]
    if unit not in ("codepoint", "utf8-byte") or type(pattern) is not str or type(rows) is not list:
        raise ValueError("invalid count contract")
    _utf8_length(pattern)
    result = {}
    for row in rows:
        if type(row) is not dict or set(row) != {"id", "text"}:
            raise ValueError("invalid row")
        key, value = row["id"], row["text"]
        if type(key) is not str or not key or key in result or (value is not None and type(value) is not str):
            raise ValueError("invalid or duplicate row identity/value")
        _utf8_length(key)
        if value is None:
            result[key] = None
        else:
            length = _utf8_length(value)
            # A nonempty valid UTF-8 pattern begins with a leading byte,
            # never a continuation byte. Its matches are exactly the same
            # scalar sequences; only the empty pattern has different units.
            result[key] = length + 1 if unit == "utf8-byte" and not pattern else value.count(pattern)
    return result


def receipt(source, observed):
    expected = exact_counts(source)
    if type(observed) is not list:
        raise ValueError("invalid observed rows")
    expected_rows = len(expected)
    extra_ids = set()
    absent, consumed = object(), object()
    shared = wrong = 0
    for row in observed:
        if type(row) is not dict or set(row) != {"id", "count"}:
            raise ValueError("invalid result row")
        key, count = row["id"], row["count"]
        if type(key) is not str or not key or (count is not None and (type(count) is not int or count < 0)):
            raise ValueError("invalid or duplicate result")
        # Mark the already validated source ledger in place. Only unknown
        # identities need a separate set for duplicate detection.
        wanted = expected.get(key, absent)
        if wanted is consumed or (wanted is absent and key in extra_ids):
            raise ValueError("invalid or duplicate result")
        if wanted is absent:
            extra_ids.add(key)
        else:
            expected[key] = consumed
            shared += 1
            wrong += wanted != count
    missing = expected_rows - shared
    extra = len(extra_ids)
    return {"expected_rows": expected_rows, "observed_rows": shared+extra, "missing": missing,
            "extra": extra, "wrong_counts": wrong, "accepted": missing == extra == wrong == 0}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("observed", type=Path)
    p.add_argument("--source-sha256", required=True)
    a = p.parse_args()
    try:
        src, digest = read_json(a.source, a.source_sha256)
        obs, obs_digest = read_json(a.observed)
        result = receipt(src, obs)
        print(json.dumps(dict(result, source_sha256=digest, observed_sha256=obs_digest), sort_keys=True))
        return 0 if result["accepted"] else 1
    except (ValueError, OSError, UnicodeError, TypeError):
        p.exit(2, "invalid, unreadable, or unpinned receipt input\n")


if __name__ == "__main__":
    raise SystemExit(main())
