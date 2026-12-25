"""Compare actual CPython CSV record/field results under four line-source policies."""
import argparse
import csv
import io
import json
from pathlib import Path
import sys

MAX_BYTES=2*1024*1024


def parse(source):
    # Strict csv grammar, standard comma dialect. A CSV field is not a line.
    return list(csv.reader(source,strict=True))


def assess(raw):
    if len(raw)>MAX_BYTES:
        raise ValueError("input too large")
    text=raw.decode("utf-8","strict")
    reference=parse(io.StringIO(text,newline=""))
    shape=[len(r) for r in reference]
    modes={
        "universal_newlines":io.StringIO(text,newline=None),
        "splitlines":text.splitlines(),
        "splitlines_keepends":text.splitlines(keepends=True),
        "split_lf":text.split("\n"),
    }
    results={}
    for mode,source in modes.items():
        try:
            rows=parse(source)
        except csv.Error:
            results[mode]={"parsed":False,"same_rows":False}
            continue
        same_shape=[len(r) for r in rows]==shape
        changed=sum(a!=b for r,s in zip(reference,rows) for a,b in zip(r,s)) if same_shape else None
        results[mode]={"parsed":True,"row_count":len(rows),"same_shape":same_shape,
                       "same_rows":rows==reference,"different_cells_if_aligned":changed}
    return {"reference_row_count":len(reference),"reference_field_count":sum(shape),
            "comparison":results}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_file",type=Path)
    args=p.parse_args(argv)
    try:
        with args.csv_file.open("rb") as f:raw=f.read(MAX_BYTES+1)
        result=assess(raw)
    except (OSError,ValueError,csv.Error) as exc:
        print("comparison unavailable: "+type(exc).__name__,file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0 if all(v["same_rows"] for v in result["comparison"].values()) else 1


if __name__=="__main__":
    raise SystemExit(main())
