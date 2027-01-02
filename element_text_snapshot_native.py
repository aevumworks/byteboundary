"""Bounded real TreeBuilder tests: copies at comment/PI flush boundaries."""
import copy,json,sys
from xml.etree import ElementTree as ET
from element_text_snapshot import shallow_snapshot

def event(builder,kind):
    if kind=="comment":builder.comment("marker")
    else:builder.pi("marker","data")

def case(field,parts,later,first,second,adapter):
    b=ET.TreeBuilder()
    root=b.start("root",{"label":"r"})
    if field=="tail":target=b.start("child",{"label":"c"});b.end("child")
    else:target=root
    for t in parts:b.data(t)
    event(b,first)
    snapshot=shallow_snapshot(target) if adapter else copy.copy(target)
    # Do not read snapshot or target text/tail until after the later flush.
    for t in later:b.data(t)
    event(b,second)
    b.end("root");b.close()
    return [getattr(snapshot,field),getattr(target,field)]

def run():
    records=[]
    for field in ("text","tail"):
        for parts in (["one"],["first","second"],["空","𐐀","🙂"],["","one",""]):
            for later in (["later"],["后","🙂"]):
                for first in ("comment","pi"):
                    for second in ("comment","pi"):
                        want=["".join(parts),"".join(parts+later)]
                        raw=case(field,parts,later,first,second,False)
                        adapted=case(field,parts,later,first,second,True)
                        records.append({"field":field,"parts":parts,"later":later,"first":first,"second":second,
                                        "expected":want,"raw":raw,"adapter":adapted})
                        if adapted!=want:raise AssertionError("snapshot or completed text differed")
    return {"python":sys.version.split()[0],"records":records}

if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
