"""Validate full-match source coverage separately from decoded token bytes.

Offsets are Python Unicode character positions, not byte or grapheme offsets.
No tokenizer, model registry, external service, or model vocabulary required.
"""
import hashlib

def audit(text, spans, observed):
    if not isinstance(text, str) or type(observed) is not bytes:
        raise TypeError("expected source str and decoded bytes")
    source=text.encode("utf-8",errors="strict")
    cursor=0
    complete=True
    for start,end in spans:
        if type(start) is not int or type(end) is not int or not 0<=start<end<=len(text):
            raise ValueError("invalid nonempty source span")
        if start<cursor:
            raise ValueError("overlapping or out-of-order source spans")
        if start!=cursor:
            complete=False
        cursor=end
    complete=complete and cursor==len(text)
    return {"coverage_complete":complete,"decoded_exact":observed==source,
            "accepted":complete and observed==source,
            "source_bytes":len(source),"decoded_bytes":len(observed),
            "source_sha256":hashlib.sha256(source).hexdigest(),
            "decoded_sha256":hashlib.sha256(observed).hexdigest()}
