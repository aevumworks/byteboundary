"""Count valid UTF-8 fresh-decoder cut sets without enumerating partitions."""

import argparse
import codecs
import json
from math import comb
from pathlib import Path


def _count(gaps, max_parts):
    return sum(comb(gaps, k) for k in range(min(gaps + 1, max_parts)))


def count_stream(source, max_parts=3, read_size=65536):
    """Strictly validate the whole input and count its bytes and code points.

    Only plain UTF-8 is supported. These are exact mathematical counts,
    not observed executions of a decoder on each partition.
    """
    if type(max_parts) is not int or not 1 <= max_parts <= 3:
        raise ValueError("max_parts must be 1..3")
    if type(read_size) is not int or read_size < 1:
        raise ValueError("read_size must be a positive integer")
    decoder = codecs.getincrementaldecoder("utf-8")(errors="strict")
    n = c = 0
    while block := source.read(read_size):
        n += len(block)
        c += len(decoder.decode(block, final=False))
    c += len(decoder.decode(b"", final=True))
    total = _count(max(n - 1, 0), max_parts)
    safe = _count(max(c - 1, 0), max_parts)
    return {
        "method": "exact_utf8_boundary_count",
        "encoding": "utf-8",
        "bytes": n,
        "codepoints": c,
        "max_parts": max_parts,
        "partitions": total,
        "independent_matching_partitions": safe,
        "independent_mismatching_partitions": total - safe,
        "enumerated_partitions": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--max-parts", type=int, choices=(1, 2, 3), default=3)
    args = parser.parse_args()
    try:
        with args.file.open("rb") as source:
            result = count_stream(source, args.max_parts)
    except UnicodeDecodeError:
        parser.error("input is not well-formed UTF-8; use the exhaustive audit on a short excerpt")
    except OSError:
        parser.error("could not read input file")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
