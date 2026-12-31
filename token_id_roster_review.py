"""Read-only, pinned comparison of independently approved token-ID sequences."""
import argparse
import hashlib
import json
from pathlib import Path

LIMIT = 4 * 1024 * 1024


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def load(path, pin=None):
    with Path(path).open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("file too large")
    digest = hashlib.sha256(data).hexdigest()
    if pin is not None and digest != pin:
        raise ValueError("approved roster hash mismatch")
    records = json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
    if not isinstance(records, list):
        raise ValueError("expected record list")
    seen = set()
    for row in records:
        if not isinstance(row, dict) or set(row) != {"key", "text", "ids"}:
            raise ValueError("invalid record fields")
        key, text, ids = row["key"], row["text"], row["ids"]
        if not isinstance(key, str) or not key or key in seen or not isinstance(text, str):
            raise ValueError("invalid or duplicate record identity")
        key.encode("utf-8")
        text.encode("utf-8")
        seen.add(key)
        if not isinstance(ids, list) or any(type(i) is not int or not 0 <= i < 2**32 for i in ids):
            raise ValueError("expected unsigned 32-bit token IDs")
    return records, digest


def review(approved, observed, approved_sha256):
    try:
        a, apin = load(approved, approved_sha256)
        b, bpin = load(observed)
    except (OSError, ValueError, UnicodeError, RecursionError):
        return {"status": "unavailable"}
    if not a:
        return {"status": "unavailable"}
    observed_by_key = {row["key"]: row for row in b}
    approved_keys = {row["key"] for row in a}
    missing = [i for i, row in enumerate(a) if row["key"] not in observed_by_key]
    extra = [i for i, row in enumerate(b) if row["key"] not in approved_keys]
    text_changed = []
    ids_changed = []
    for i, row in enumerate(a):
        other = observed_by_key.get(row["key"])
        if other is None:
            continue
        if row["text"] != other["text"]:
            text_changed.append(i)
        if row["ids"] != other["ids"]:
            ids_changed.append(i)
    order_changed = [row["key"] for row in a if row["key"] in observed_by_key] != [
        row["key"] for row in b if row["key"] in approved_keys]
    return {"status": "different" if any((missing, extra, text_changed, ids_changed, order_changed)) else "match",
            "approved_sha256": apin, "observed_sha256": bpin, "approved_count": len(a),
            "observed_count": len(b), "missing_positions": missing, "extra_positions": extra,
            "text_changed_positions": text_changed, "ids_changed_positions": ids_changed,
            "order_changed": order_changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("approved")
    parser.add_argument("observed")
    parser.add_argument("--approved-sha256", required=True)
    args = parser.parse_args()
    result = review(args.approved, args.observed, args.approved_sha256)
    print(json.dumps(result, sort_keys=True))
    return {"match": 0, "different": 1, "unavailable": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
