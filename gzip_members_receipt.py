"""Bounded concatenated gzip member receipt with optional independent expectations."""
import argparse
import hashlib
import json
import re
import sys
import zlib

MAX_BYTES=16*1024*1024
MAX_MEMBERS=1024


def receipt(chunks,*,max_input=MAX_BYTES,max_output=MAX_BYTES,max_members=MAX_MEMBERS):
    """Validate each member's native EOF before exposing any aggregate digest."""
    if any(type(n)is not int or not 0<=n<=MAX_BYTES for n in (max_input,max_output)):
        raise ValueError("invalid byte budget")
    if type(max_members)is not int or not 1<=max_members<=MAX_MEMBERS:
        raise ValueError("invalid member budget")
    decoder=None
    total_input=total_output=offset=0
    aggregate=hashlib.sha256()
    members=[]
    for chunk in chunks:
        if not isinstance(chunk,bytes):raise ValueError("expected byte chunks")
        total_input+=len(chunk)
        if total_input>max_input:raise ValueError("compressed byte budget")
        pending=chunk
        while pending:
            if decoder is None:
                if len(members)>=max_members:raise ValueError("member budget")
                decoder=zlib.decompressobj(31)
                member_digest=hashlib.sha256()
                member_bytes=member_output=0
            try:out=decoder.decompress(pending,max_output-total_output+1)
            except zlib.error as exc:raise ValueError("invalid gzip member or trailing bytes") from exc
            total_output+=len(out)
            if total_output>max_output:raise ValueError("decoded byte budget")
            unused=decoder.unused_data
            if decoder.unconsumed_tail and (not decoder.eof or decoder.unconsumed_tail!=unused):
                raise ValueError("decoded byte budget or incomplete consumption")
            consumed=len(pending)-len(unused)
            if consumed<0 or (not consumed and not decoder.eof):raise ValueError("no native progress")
            member_bytes+=consumed;member_output+=len(out)
            member_digest.update(out);aggregate.update(out)
            if decoder.eof:
                if member_bytes<=0:raise ValueError("empty compressed member")
                members.append({"start":offset,"end":offset+member_bytes,
                                "decoded_bytes":member_output,"sha256":member_digest.hexdigest()})
                offset+=member_bytes
                decoder=None
                pending=unused
            else:
                if unused:raise ValueError("unexpected native trailing data")
                pending=b""
    if decoder is not None or not members or offset!=total_input:
        raise ValueError("incomplete gzip member sequence")
    return {"compressed_bytes":total_input,"decoded_bytes":total_output,
            "member_count":len(members),"members":members,"sha256":aggregate.hexdigest()}


def qualify(result,expected_members=None,expected_sha256=None):
    if expected_members is not None and (type(expected_members)is not int or not 1<=expected_members<=MAX_MEMBERS):
        raise ValueError("invalid expected member count")
    if expected_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}",expected_sha256):
        raise ValueError("expected lowercase SHA-256")
    count_matches=None if expected_members is None else result["member_count"]==expected_members
    digest_matches=None if expected_sha256 is None else result["sha256"]==expected_sha256
    return {**result,"complete_member_sequence":True,"expected_member_count_matches":count_matches,
            "expected_decoded_sha256_matches":digest_matches,
            "matched":count_matches is not False and digest_matches is not False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    p.add_argument("--expected-members",type=int)
    p.add_argument("--expected-sha256")
    p.add_argument("--max-input",type=int,default=MAX_BYTES)
    p.add_argument("--max-output",type=int,default=MAX_BYTES)
    p.add_argument("--max-members",type=int,default=MAX_MEMBERS)
    a=p.parse_args()
    try:
        with open(a.file,"rb") as f:
            r=receipt(iter(lambda:f.read(65536),b""),max_input=a.max_input,
                      max_output=a.max_output,max_members=a.max_members)
        result=qualify(r,a.expected_members,a.expected_sha256)
    except (OSError,ValueError,TypeError):
        print("gzip member evidence unavailable",file=sys.stderr);return 2
    print(json.dumps(result,indent=2))
    return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
