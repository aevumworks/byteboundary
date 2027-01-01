"""Native synthetic boundary dates; no real records or timezone conversion."""
from datetime import date,timedelta
from importlib.metadata import version
import json
from pathlib import Path
import sys
import pendulum
from weekday_date_receipt import parse,review


def run():
    records,native,control={},{},{}
    for base in (date(2024,2,26),date(2024,12,28),date(2030,1,1),date(2032,2,26)):
        for offset in range(7):
            d=base+timedelta(days=offset)
            key=f"row-{len(records)+1:03d}"
            text=pendulum.datetime(d.year,d.month,d.day).format("YYYY-MM-DD d")
            records[key]=text
            native[key]=pendulum.from_format(text,"YYYY-MM-DD d").to_date_string()
            control[key]=parse(text,"sunday-zero")
    plan={"convention":"sunday-zero","records":records}
    summary={"version":version("pendulum"),"records":len(records),
             "native_mismatches":len(review(plan,native)["mismatch_ids"]),
             "control_mismatches":len(review(plan,control)["mismatch_ids"])}
    return {"summary":summary,"plan":plan,"native":native,"control":control}


if __name__=="__main__":
    r=run()
    Path(sys.argv[1]).write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(json.dumps(r["summary"],sort_keys=True))
