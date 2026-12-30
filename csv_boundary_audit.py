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
    modes={
        "universal_newlines":lambda:io.StringIO(text,newline=None),
        "splitlines":text.splitlines,
        "splitlines_keepends":lambda:text.splitlines(keepends=True),
        "split_lf":lambda:text.split("\n"),
    }
    def compare_source(source):
        # Retain only the approved native reference. Each alternate line
        # source is created and parsed separately; late parser failures
        # still override earlier mismatches, as in the materialized path.
        count=changed=0
        same_shape=same_rows=True
        try:
            for row in csv.reader(source,strict=True):
                if count>=len(reference):
                    same_shape=same_rows=False
                else:
                    expected=reference[count]
                    if len(row)!=len(expected):same_shape=False
                    if row!=expected:
                        same_rows=False
                        if same_shape:changed+=sum(a!=b for a,b in zip(row,expected))
                count+=1
        except csv.Error:
            return {"parsed":False,"same_rows":False}
        if count!=len(reference):same_shape=same_rows=False
        return {"parsed":True,"row_count":count,"same_shape":same_shape,
                "same_rows":same_rows,"different_cells_if_aligned":changed if same_shape else None}
    results={mode:compare_source(factory()) for mode,factory in modes.items()}
    return {"reference_row_count":len(reference),"reference_field_count":sum(map(len,reference)),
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
