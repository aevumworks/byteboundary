"""Synthetic file delivery replay; generate the same text in two NFD-equivalent UTF-8 representations."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unicodedata as ud

from decomposition_digest import compare,file_receipt


def replay():
    source="\ufeffé\u0323가ﬃ鹈鹕🚲\r\n"
    count=50_000
    with TemporaryDirectory() as tmp:
        a,b=Path(tmp)/"reference.txt",Path(tmp)/"delivery.txt"
        raw=source.encode()*count
        expected=ud.normalize("NFD",source).encode()*count
        a.write_bytes(raw);b.write_bytes(expected)
        result=compare(file_receipt(a,17,form="NFD"),file_receipt(b,65536,form="NFD"))
        assert result["normalized_digest_matches"] and not result["raw_digest_matches"]
        for path in (a,b):
            repeated=file_receipt(path,4096,form="NFD")
            assert repeated["normalized_sha256"]==hashlib.sha256(expected).hexdigest()
        return {"repetitions":count,"reference_chunk_bytes":17,"delivery_chunk_bytes":65536,
                "second_replay_chunk_bytes":4096,"receipt":result}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
