"""Actual synthetic file replay for strict UTF-8 NFC and NFKC receipts."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unicodedata as ud

from decomposition_digest import compare,file_receipt


def replay():
    source="\ufeffe\u0301\u0323\u1100\u1161\u11a8ﬃ鹈鹕🚲\r\n"
    count=50_000
    raw=source.encode()*count
    cases={}
    with TemporaryDirectory() as tmp:
        root=Path(tmp);a=root/"reference.txt"
        a.write_bytes(raw)
        for form in ("NFC","NFKC"):
            b=root/f"{form}.txt"
            expected=ud.normalize(form,source*count).encode()
            b.write_bytes(expected)
            result=compare(file_receipt(a,17,form=form),file_receipt(b,65536,form=form))
            assert result["normalized_digest_matches"] and not result["raw_digest_matches"]
            assert result["reference"]["normalized_sha256"]==hashlib.sha256(expected).hexdigest()
            for path in (a,b):
                repeated=file_receipt(path,4096,form=form)
                assert repeated["normalized_sha256"]==hashlib.sha256(expected).hexdigest()
            assert a.read_bytes()==raw and b.read_bytes()==expected
            cases[form]=result
    return {"repetitions":count,"reference_chunk_bytes":17,"delivery_chunk_bytes":65536,
            "second_replay_chunk_bytes":4096,"receipts":cases}


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
