"""Offline synthetic educational/native token coverage comparison."""
import json
from token_coverage_receipt import audit

PATTERNS=(
    ("control",r"\p{L}+\s*|[\s\S]"),
    ("single-capture",r"(\p{L}+)\s*|[\s\S]"),
    ("two-captures",r"(\p{L}+)(\s*)|[\s\S]"),
    ("nested-single",r"(\p{L}+\s*)|[\s\S]"),
    ("capture-all",r"(\p{L}+\s*|[\s\S])"),
    ("optional-single",r"\p{L}+(\s+)?|[\s\S]"),
)
TEXTS=("", "abc", "猫", "a b ", "é  café!", "中文\t字", "a\nb", "😀 a", "42", "e\u0301", " \r\n", "אב ג", "a!b?", "猫  😀\n", "a\u00a0b", "abc   xyz")
TRAIN="abc abc abc abc abc  猫猫 猫猫\nabc abc café café! "
def replay():
    import regex,tiktoken
    from tiktoken._educational import SimpleBytePairEncoding,bpe_encode,bpe_train
    rows={}
    baseline={bytes([x]):x for x in range(256)}
    for token in (b"ab",b"abc",b"bc",b"a ",b"c ",b"  "):
        baseline[token]=len(baseline)
    ref_train=bpe_train(TRAIN,260,PATTERNS[0][1],visualise=None)
    for name,pattern in PATTERNS:
        compiled=regex.compile(pattern)
        educational_good=educational_wrong=educational_errors=native_good=segment_good=0
        for value in TEXTS:
            matches=list(compiled.finditer(value))
            spans=[m.span() for m in matches]
            # Native encoding uses local, synthetic vocabulary only.
            native=tiktoken.Encoding(name="synthetic",pat_str=pattern,mergeable_ranks=baseline,special_tokens={})
            actual=native.decode_bytes(native.encode_ordinary(value))
            native_good+=audit(value,spans,actual)["accepted"]
            e=SimpleBytePairEncoding(pat_str=pattern,mergeable_ranks=baseline)
            try:
                result=e.decode_bytes(e.encode(value,visualise=None))
            except AttributeError:
                educational_errors+=1
            else:
                good=audit(value,spans,result)["accepted"]
                educational_good+=good
                educational_wrong+=not good
            # Explicit full-match per-piece ordinary BPE control.
            tokens=[t for m in matches for t in bpe_encode(baseline,m.group(0).encode("utf-8"),visualise=None)]
            segment_good+=audit(value,spans,e.decode_bytes(tokens))["accepted"]
        try:
            trained=bpe_train(TRAIN,260,pattern,visualise=None)
            training="same-ranks" if trained==ref_train else "different-ranks"
        except AttributeError:
            training="capture-tuple-error"
        except ValueError as exc:
            if str(exc)!="max() iterable argument is empty": raise
            training="pair-exhausted"
        rows[name]={"educational_exact":educational_good,"educational_mismatch":educational_wrong,
                    "educational_errors":educational_errors,"native_exact":native_good,
                    "full_match_control_exact":segment_good,"training":training}
    return {"tiktoken":tiktoken.__version__,"regex":regex.__version__,"inputs_per_pattern":len(TEXTS),"rows":rows}
if __name__=="__main__": print(json.dumps(replay(),sort_keys=True))
