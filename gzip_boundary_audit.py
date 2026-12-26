"""Bounded, single-member gzip receipt: decoded bytes remain provisional until EOF."""
import argparse
import gzip
import hashlib
import json
import sys
import zlib

MAX_BYTES = 16 * 1024 * 1024


def receipt(chunks, *, max_input=MAX_BYTES, max_output=MAX_BYTES):
    """Return a digest only after one complete native gzip member is validated.

    This is deliberately not a general gzip reader: concatenated members and
    all trailing bytes, including zero padding, are rejected.
    """
    for limit in (max_input, max_output):
        if type(limit) is not int or not 0 <= limit <= MAX_BYTES:
            raise ValueError("invalid byte budget")
    decoder = zlib.decompressobj(31)
    digest = hashlib.sha256()
    input_bytes = output_bytes = 0
    for chunk in chunks:
        if not isinstance(chunk, bytes):
            raise ValueError("expected byte chunks")
        input_bytes += len(chunk)
        if input_bytes > max_input:
            raise ValueError("compressed byte budget exceeded")
        if not chunk:
            continue
        if decoder.eof:
            raise ValueError("unexpected bytes after gzip member")
        try:
            output = decoder.decompress(chunk, max_output - output_bytes + 1)
        except zlib.error as exc:
            raise ValueError("invalid gzip member") from exc
        output_bytes += len(output)
        if output_bytes > max_output or decoder.unconsumed_tail:
            raise ValueError("decoded byte budget exceeded")
        if decoder.unused_data:
            raise ValueError("unexpected bytes after gzip member")
        digest.update(output)
    if not decoder.eof:
        raise ValueError("incomplete gzip member")
    return {"compressed_bytes": input_bytes, "decoded_bytes": output_bytes,
            "sha256": digest.hexdigest(), "complete_single_member": True}


def replay():
    payload = "A鹈鹕🚲\n".encode() * 100
    raw = gzip.compress(payload, mtime=0)
    silent = []
    for end in range(len(raw)):
        d = zlib.decompressobj(31)
        output = d.decompress(raw[:end]) + d.flush()
        if output == payload and not d.eof:
            silent.append(end)
        try:
            receipt([raw[:end]])
        except ValueError:
            pass
        else:
            raise AssertionError("truncated member accepted")
    expected = hashlib.sha256(payload).hexdigest()
    for cut in range(len(raw)+1):
        assert receipt([raw[:cut], b"", raw[cut:]])["sha256"] == expected
    return {"python": sys.version.split()[0], "zlib": zlib.ZLIB_RUNTIME_VERSION,
            "compressed_bytes": len(raw), "decoded_bytes": len(payload),
            "truncated_prefixes": len(raw),
            "full_payload_without_eof_offsets": silent,
            "strict_truncated_accepted": 0,
            "valid_two_chunk_partitions": len(raw)+1}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", nargs="?")
    p.add_argument("--max-input", type=int, default=MAX_BYTES)
    p.add_argument("--max-output", type=int, default=MAX_BYTES)
    args = p.parse_args()
    if args.file is None:
        print(json.dumps(replay(), indent=2))
        return 0
    try:
        with open(args.file, "rb") as f:
            result = receipt(iter(lambda: f.read(65536), b""),
                             max_input=args.max_input, max_output=args.max_output)
    except (OSError, ValueError) as exc:
        print(f"gzip receipt rejected: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
