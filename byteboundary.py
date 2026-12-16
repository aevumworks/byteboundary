"""Find byte partitions that change Unicode decoding for one declared codec."""
import argparse
import codecs
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path

CODECS = {"ascii","iso8859-1","utf-8","utf-8-sig","utf-16-le","utf-16-be","gb18030"}
POLICIES = {"replace","strict","ignore"}
PARTITION_BUDGET = 200_000
BYTE_WORK_BUDGET = 40_000_000
MAX_INPUT_BYTES = 256 * 1024

class _WorkBudgetExceeded(ValueError):
    """Distinguish budget rejection from bad encoding or input syntax."""

def _partition_count(n, max_parts):
    return sum(comb(max(n-1, 0), i) for i in range(min(max_parts, max(n, 1))))

def _within_budget(n, count):
    return (n <= MAX_INPUT_BYTES and count <= PARTITION_BUDGET
            and n * count <= BYTE_WORK_BUDGET)

def _max_input_length(max_parts):
    # Both partition count and bytes × partitions are nondecreasing in n,
    # so find the last accepted length using the same predicate as scan().
    low, high = 0, MAX_INPUT_BYTES
    while low < high:
        mid = (low + high + 1) // 2
        if _within_budget(mid, _partition_count(mid, max_parts)):
            low = mid
        else:
            high = mid - 1
    return low

def _budget_message(n, max_parts):
    limit = _max_input_length(max_parts)
    message = (f"input exceeds the exhaustive work budget for --max-parts {max_parts} "
               f"(limit: {limit} bytes).")
    if max_parts == 3:
        single_cut_limit = _max_input_length(2)
        if n <= single_cut_limit:
            message += " Rerun with --max-parts 2 to test single cuts only, not two-cut cases."
        else:
            message += (f" For single cuts only, use --max-parts 2 with an excerpt "
                        f"of at most {single_cut_limit} bytes.")
        message += f" To keep two-cut coverage, use an excerpt of at most {limit} bytes."
    else:
        message += f" Use an excerpt of at most {limit} bytes."
    return message + " --max-parts 1 checks uncut input only; it does not test boundaries."

def partitions(n,max_parts):
    if type(n) is not int or n<0 or type(max_parts) is not int or not 1<=max_parts<=3:
        raise ValueError("length must be nonnegative; max_parts must be 1..3")
    yield ()
    for count in range(1,min(max_parts,max(n,1))):
        yield from combinations(range(1,n),count)

def _observe(decode):
    try:
        return dict(status="text",text=decode())
    except UnicodeDecodeError:
        # A local error's offset changes with the call/codec; compare only
        # final acceptance here, not error location or exception messages.
        return dict(status="decode_error")

def _pieces(data,cuts):
    borders=(0,*cuts,len(data))
    return [data[a:b] for a,b in zip(borders,borders[1:])]

def _stream(chunks,new_decoder,errors,flush):
    session=new_decoder(errors=errors)
    output=[session.decode(chunk,final=False) for chunk in chunks]
    if flush:
        output.append(session.decode(b"",final=True))
    return "".join(output)

def _first_diff(a,b):
    if a["status"]!=b["status"] or a["status"]!="text":
        return None
    old,new=a["text"],b["text"]
    i=next((i for i,(x,y) in enumerate(zip(old,new)) if x!=y),min(len(old),len(new)))
    return dict(codepoint_offset=i, whole=f"U+{ord(old[i]):04X}" if i<len(old) else None,
                observed=f"U+{ord(new[i]):04X}" if i<len(new) else None)

def scan(data: bytes,encoding="utf-8",errors="replace",max_parts=2):
    if type(data) is not bytes or errors not in POLICIES:
        raise ValueError("need raw bytes and a standard strict/replace/ignore policy")
    try:
        encoding=codecs.lookup(encoding).name
    except LookupError as e:
        raise ValueError("unknown encoding") from e
    if encoding not in CODECS:
        raise ValueError("unsupported finite-audit encoding")
    if type(max_parts) is not int or not 1<=max_parts<=3:
        raise ValueError("max_parts must be 1..3")
    n=len(data)
    count=_partition_count(n,max_parts)
    if not _within_budget(n,count):
        raise _WorkBudgetExceeded("input exceeds the exhaustive work budget; pass a shorter workload or fewer parts")
    decoder=codecs.getincrementaldecoder(encoding)
    whole=_observe(lambda:data.decode(encoding,errors))
    outcomes={name:dict(matches=0,mismatches=0,first_mismatch=None)
              for name in ("independent","stream","stream_without_eof")}
    masks={}
    for cuts in partitions(n,max_parts):
        chunks=_pieces(data,cuts)
        seen={
            "independent":_observe(lambda:"".join(c.decode(encoding,errors) for c in chunks)),
            "stream":_observe(lambda:_stream(chunks,decoder,errors,True)),
            "stream_without_eof":_observe(lambda:_stream(chunks,decoder,errors,False)),
        }
        changed=[]
        for name,outcome in seen.items():
            current=outcomes[name]
            if outcome==whole:
                current["matches"]+=1
            else:
                changed.append(name)
                current["mismatches"]+=1
                if current["first_mismatch"] is None:
                    current["first_mismatch"]=dict(cuts=cuts,observed=outcome,
                                                   difference=_first_diff(whole,outcome))
        key="+".join(changed) if changed else "none"
        masks[key]=masks.get(key,0)+1
    return dict(encoding=encoding,errors=errors,bytes=n,sha256=sha256(data).hexdigest(),
                max_parts=max_parts,partitions=count,whole=whole,outcomes=outcomes,disjoint_masks=masks)

def _summary(report):
    # Project only fields intentionally allowed in the summary. Never copy a
    # whole observation or difference: those contain input-derived characters.
    modes = ("independent", "stream", "stream_without_eof")
    outcomes = {}
    for name in modes:
        outcome = report["outcomes"][name]
        first = outcome["first_mismatch"]
        outcomes[name] = dict(
            matches=outcome["matches"], mismatches=outcome["mismatches"],
            first_mismatch=None if first is None else dict(
                cuts=first["cuts"], observed=dict(status=first["observed"]["status"])),
        )
    known_masks = ("none", *("+".join(group) for i in range(1, len(modes) + 1)
                             for group in combinations(modes, i)))
    return dict(
        summary=True, encoding=report["encoding"], errors=report["errors"],
        bytes=report["bytes"], max_parts=report["max_parts"],
        partitions=report["partitions"], whole=dict(status=report["whole"]["status"]),
        outcomes=outcomes, disjoint_masks={mask: report["disjoint_masks"][mask]
                                         for mask in known_masks if mask in report["disjoint_masks"]},
    )

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    src=parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--hex",help="raw bytes encoded as hex pairs")
    src.add_argument("--file",type=Path,help="read raw local bytes")
    parser.add_argument("--encoding",default="utf-8")
    parser.add_argument("--errors",choices=sorted(POLICIES),default="replace")
    parser.add_argument("--max-parts",type=int,choices=[1,2,3],default=2,
                        help="1: uncut only; 2: include single cuts; 3: also include two-cut cases")
    parser.add_argument("--summary", action="store_true",
                        help="omit text, code points and input hash; retains size and cut offsets")
    args=parser.parse_args()
    try:
        if args.file:
            with args.file.open("rb") as f:
                data=f.read(MAX_INPUT_BYTES+1)
        else:
            data=bytes.fromhex(args.hex)
        result=scan(data,args.encoding,args.errors,args.max_parts)
    except _WorkBudgetExceeded:
        parser.error(_budget_message(len(data), args.max_parts))
    except OSError as e:
        parser.error("could not read input file" if args.summary else str(e))
    except ValueError as e:
        parser.error("could not scan input; check the encoding or hex syntax"
                     if args.summary else str(e))
    print(json.dumps(_summary(result) if args.summary else result,
                     ensure_ascii=True, indent=2, sort_keys=True))

if __name__=="__main__":
    main()
