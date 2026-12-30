"""Check exact portable env-shebang bytes without executing delivered source."""
import argparse
import hashlib
import json
from pathlib import Path

LIMIT = 4 * 1024 * 1024
BOM = b"\xef\xbb\xbf"
RUNTIMES = ("node", "python3")


def inspect(raw, runtime):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= LIMIT or runtime not in RUNTIMES:
        raise ValueError("bounded source and known runtime required")
    # Strict UTF-8 is part of this narrow delivery contract.
    try: raw.decode("utf-8")
    except UnicodeDecodeError: valid=False
    else: valid=True
    has_bom = raw.startswith(BOM)
    prefix = raw[len(BOM):] if has_bom else raw
    first, sep, _ = prefix.partition(b"\n")
    crlf = bool(sep and first.endswith(b"\r"))
    line = first[:-1] if crlf else first
    expected = b"#!/usr/bin/env " + runtime.encode("ascii")
    checks = {"utf8": valid, "no_initial_bom": not has_bom,
              "exact_shebang_text": line==expected,
              "lf_terminated_shebang": bool(sep) and not crlf}
    return {"scope":"exact_portable_env_shebang_source_bytes",
            "runtime":runtime,"sha256":hashlib.sha256(raw).hexdigest(),
            "checks":checks,"matches":all(checks.values()),
            "source_executed":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("--runtime",choices=RUNTIMES,required=True)
    a=p.parse_args()
    try:
        with a.source.open("rb") as f: raw=f.read(LIMIT+1)
        result=inspect(raw,a.runtime)
    except (OSError,ValueError,TypeError):p.exit(2,"source evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matches"])


if __name__=="__main__":raise SystemExit(main())
