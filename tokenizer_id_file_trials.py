"""Compare captured native before/after ID rosters without changing either."""
import hashlib
import json
from pathlib import Path
import tempfile

from token_id_roster_review import review
from tokenizer_added_identity_replay import replay


def main():
    native = replay()
    counts = {"match": 0, "different": 0, "unavailable": 0}
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp)/"approved.json", Path(tmp)/"observed.json"
        for row in native["rows"]:
            for file, field in ((a, "before"), (b, "after")):
                records = [dict(key=str(i), text=q, ids=ids)
                           for i,(q,ids) in enumerate(zip(row["queries"], row[field]))]
                file.write_bytes(json.dumps(records,ensure_ascii=False).encode("utf-8"))
            pin = hashlib.sha256(a.read_bytes()).hexdigest()
            before = b.read_bytes()
            receipt = review(a,b,pin)
            assert receipt["status"] == ("match" if row["encoding_match"] else "different")
            assert not receipt["text_changed_positions"] and not receipt["order_changed"]
            assert hashlib.sha256(a.read_bytes()).hexdigest() == pin and b.read_bytes() == before
            counts[receipt["status"]] += 1
    assert sum(counts.values()) == 24 and counts["unavailable"] == 0
    if native["tokenizers"] == "1.0.1":
        assert counts["match"] == 24
    print(json.dumps({"version":native["tokenizers"],"cases":len(native["rows"]),**counts},sort_keys=True))


if __name__ == "__main__":
    main()
