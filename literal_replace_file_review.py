"""Read-only acceptance of rows transformed under an approved ASCII literal edit plan."""
import argparse
import json
from pathlib import Path

from literal_count_receipt import MAX_BYTES, read_json
from literal_replace_budget import replace_literal


def _roster(rows):
    if type(rows) is not list:
        raise ValueError("invalid row roster")
    by_id = {}
    for row in rows:
        if type(row) is not dict or set(row) != {"id", "text"}:
            raise ValueError("invalid row fields")
        key, value = row["id"], row["text"]
        if type(key) is not str or not key or key in by_id:
            raise ValueError("invalid or duplicate row identity")
        key.encode("utf-8", "strict")
        if value is not None and type(value) is not str:
            raise ValueError("invalid text")
        if value is not None:
            value.encode("utf-8", "strict")
        by_id[key] = value
    return by_id


def review(source_path, observed_path, source_sha256):
    """Exit policy is match/different/unavailable; positions are zero-based."""
    try:
        if type(source_sha256) is not str or len(source_sha256) != 64:
            raise ValueError("missing approved pin")
        source, source_digest = read_json(Path(source_path), source_sha256)
        observed, observed_digest = read_json(Path(observed_path))
        if type(source) is not dict or set(source) != {"pattern","replacement","count","case","rows"}:
            raise ValueError("invalid edit contract")
        expected = _roster(source["rows"])
        actual = _roster(observed)
        if not expected:
            raise ValueError("empty approved roster")
        policy = source["pattern"], source["replacement"], source["count"], source["case"]
        replace_literal(None,*policy)  # validate policy before sizing
        pattern,replacement,count,case = policy
        budget = 0
        for text in expected.values():
            if text is None:
                continue
            if not text.isascii():
                raise ValueError("non-ASCII source")
            hits = text.count(pattern) if case else text.lower().count(pattern.lower())
            if count >= 0:
                hits = min(hits,count)
            budget += len(text) + hits * (len(replacement) - len(pattern))
            if budget > MAX_BYTES:
                raise ValueError("expected output exceeds receipt budget")
        for key, text in expected.items():
            expected[key] = replace_literal(text,*policy)
    except (OSError, ValueError, UnicodeError, RecursionError):
        return {"status": "unavailable"}
    missing = [i for i,key in enumerate(expected) if key not in actual]
    extra = [i for i,key in enumerate(actual) if key not in expected]
    wrong = [i for i,(key,value) in enumerate(expected.items()) if key in actual and actual[key] != value]
    order_changed = [k for k in expected if k in actual] != [k for k in actual if k in expected]
    return {"status":"different" if any((missing,extra,wrong,order_changed)) else "match",
            "source_sha256":source_digest,"observed_sha256":observed_digest,
            "expected_rows":len(expected),"observed_rows":len(actual),
            "missing_positions":missing,"extra_positions":extra,"changed_positions":wrong,
            "order_changed":order_changed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("observed")
    parser.add_argument("--source-sha256", required=True)
    args = parser.parse_args()
    receipt = review(args.source,args.observed,args.source_sha256)
    print(json.dumps(receipt,sort_keys=True))
    return {"match":0,"different":1,"unavailable":2}[receipt["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
