"""Native Arrow replay; safe synthetic corpus, no external data."""
import json
import pyarrow as pa
import pyarrow.compute as pc
from literal_count_receipt import exact_counts, receipt


def replay():
    texts = ["", "ab", "Σ", "日本", "🙂", "aé", "e\u0301", "é", "a\x00b", "aaa", "鹈🦤", None]
    cases = []
    for t, unit in ((pa.string(), "codepoint"), (pa.large_string(), "codepoint"),
                    (pa.binary(), "utf8-byte"), (pa.large_binary(), "utf8-byte")):
        for pattern in ("", "a", "aa", "é", "日本", "\x00"):
            source = {"unit": unit, "pattern": pattern,
                      "rows": [{"id": str(i), "text": v} for i, v in enumerate(texts)]}
            a = pa.array(texts, type=t)
            observed = [{"id": str(i), "count": v} for i,v in enumerate(pc.count_substring(a, pattern).to_pylist())]
            r = receipt(source, observed)
            control = [{"id": k, "count": v} for k, v in exact_counts(source).items()]
            assert receipt(source, control)["accepted"]
            cases.append({"type": str(t), "pattern": pattern, "wrong": r["wrong_counts"], "rows": r["expected_rows"]})
    return {"pyarrow": pa.__version__, "cases": cases, "rows": sum(c["rows"] for c in cases),
            "wrong": sum(c["wrong"] for c in cases)}


if __name__ == "__main__":
    print(json.dumps(replay(), ensure_ascii=True, sort_keys=True, indent=2))
