"""Read-only exact byte-span edit acceptance; never applies a patch."""
import argparse
import hashlib
import json
from pathlib import Path
import re

LIMIT = 4 * 1024 * 1024
SHA = re.compile(r"[0-9a-f]{64}\Z")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(source, candidate, plan):
    if type(source) is not bytes or type(candidate) is not bytes or max(len(source), len(candidate)) > LIMIT:
        raise ValueError("bounded byte inputs required")
    if type(plan) is not dict or set(plan) != {"source_sha256", "edits"} or plan["source_sha256"] != digest(source):
        raise ValueError("source pin differs")
    edits = plan["edits"]
    if type(edits) is not list or not 1 <= len(edits) <= 64:
        raise ValueError("bounded explicit edit list required")
    segments = []
    cursor = 0
    previous_start = -1
    size = len(source)
    source_view = memoryview(source)
    for edit in edits:
        if type(edit) is not dict or set(edit) != {"start","end","replacement_hex"}:
            raise ValueError("explicit span and bytes required")
        start, end, replacement = edit["start"], edit["end"], edit["replacement_hex"]
        if (type(start) is not int or type(end) is not int or not cursor <= start <= end <= len(source)
            or start <= previous_start or type(replacement) is not str or len(replacement)>2*LIMIT
            or len(replacement)%2 or not re.fullmatch(r"[0-9a-f]*", replacement)):
            raise ValueError("invalid, overlapping or ambiguous span")
        value = bytes.fromhex(replacement)
        size += len(value) - (end-start)
        if size > LIMIT:
            raise ValueError("expected output exceeds limit")
        segments.extend((source_view[cursor:start], memoryview(value)))
        previous_start, cursor = start, end
    segments.append(source_view[cursor:])
    received = memoryview(candidate)
    expected = hashlib.sha256()
    position = 0
    first = None
    for segment in segments:
        expected.update(segment)
        actual = received[position:position+len(segment)]
        if first is None and actual != segment:
            first = next((position+i for i,(x,y) in enumerate(zip(segment,actual)) if x!=y),
                         position+len(actual))
        position += len(segment)
    if first is None and len(candidate) != size:
        first = size
    return {"matches": first is None, "first_difference_byte": first,
            "source_sha256": plan["source_sha256"], "expected_sha256": expected.hexdigest(),
            "observed_sha256": digest(candidate), "expected_bytes": size, "received_bytes": len(candidate),
            "edit_count": len(edits)}


def read(path, limit):
    with Path(path).open("rb") as f:
        data = f.read(limit+1)
    if len(data)>limit:
        raise ValueError("input exceeds limit")
    return data


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate plan key")
        result[key]=value
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source"); p.add_argument("candidate"); p.add_argument("plan")
    p.add_argument("--require-plan-sha256", required=True)
    a=p.parse_args()
    try:
        raw=read(a.plan, LIMIT)
        if not SHA.fullmatch(a.require_plan_sha256) or digest(raw)!=a.require_plan_sha256:
            raise ValueError("plan pin differs")
        plan=json.loads(raw.decode("utf8"), object_pairs_hook=unique)
        result=check(read(a.source,LIMIT),read(a.candidate,LIMIT),plan)
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"byte edit evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matches"])


if __name__ == "__main__":
    raise SystemExit(main())
