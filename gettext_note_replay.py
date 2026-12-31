"""Native extraction/catalog round trip on self-generated source strings."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess,sys,tempfile
import babel,jinja2
from babel.messages.catalog import Catalog
from babel.messages.extract import extract
from babel.messages.pofile import write_po
from jinja2.ext import babel_extract
from gettext_note_receipt import capture,review
ROOT=Path(__file__).resolve().parent

def replay():
    cases=[]
    notes=["Same note","café", "中文说明", "Use with a number"]
    for strip in (False,True):
        for method in ("python","jinja"):
            for n,note in enumerate(notes):
                tag="Translators: "+note
                msg="Probe "+str(n)
                source=(f'# {tag}\n_("{msg}")\n' if method=="python" else
                        '{# '+tag+' #}\n{{ _("'+msg+'") }}\n')
                extracted=list(extract("python" if method=="python" else babel_extract,
                                       BytesIO(source.encode()),comment_tags=["Translators:"],strip_comment_tags=strip))
                assert len(extracted)==1
                _,mid,comments,ctx=extracted[0]
                cat=Catalog();cat.add(mid,auto_comments=comments,context=ctx)
                out=BytesIO();write_po(out,cat,omit_header=True,width=4096)
                expected=[{"ids":[msg],"context":None,"auto_comments":[note if strip else tag]}]
                result=review(expected,capture(out.getvalue()))
                cases.append({"method":method,"strip":strip,"message":msg,"matched":result["matched"],
                              "observed_comments":capture(out.getvalue())[0]["auto_comments"]})
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        plan=[{"ids":["Open"],"context":"verb","auto_comments":["Translators: command"]},
              {"ids":["Open"],"context":"adjective","auto_comments":["Translators: state"]},
              {"ids":["item","items"],"context":None,"auto_comments":["Translators: inventory","Translators: keep plural distinction"]}]
        a=d/"approved.json";a.write_text(json.dumps(plan),encoding="utf-8");pin=hashlib.sha256(a.read_bytes()).hexdigest()
        checks=[]
        for name,expected_exit in (("exact",0),("lost-tag",1),("swapped",1),("user-comment",1),("wrong-pin",2),("missing-message",1),("reordered-notes",1)):
            cat=Catalog()
            for index,row in enumerate(plan):
                if name=="missing-message" and index==1:continue
                notes=row["auto_comments"]
                if name=="lost-tag":notes=[note.split(": ",1)[1] for note in notes]
                if name=="swapped" and index<2:notes=plan[1-index]["auto_comments"]
                if name=="reordered-notes":notes=notes[::-1]
                cat.add(tuple(row["ids"]) if len(row["ids"])==2 else row["ids"][0],context=row["context"],auto_comments=[] if name=="user-comment" else notes,
                        user_comments=notes if name=="user-comment" else [])
            p=d/(name+".po")
            with p.open("wb") as f:write_po(f,cat,omit_header=True,width=4096)
            before=hashlib.sha256(p.read_bytes()).hexdigest()
            r=subprocess.run([sys.executable,"-B",str(ROOT/"gettext_note_receipt.py"),str(a),str(p),
                              "--require-approved-sha256","0"*64 if name=="wrong-pin" else pin],capture_output=True,check=False)
            assert r.returncode==expected_exit,(name,r.returncode,r.stdout,r.stderr)
            assert before==hashlib.sha256(p.read_bytes()).hexdigest()
            checks.append({"case":name,"exit":r.returncode})
        assert pin==hashlib.sha256(a.read_bytes()).hexdigest()
    return {"jinja":jinja2.__version__,"babel":babel.__version__,"cases":cases,"cli":checks,"inputs_unchanged":True}
if __name__=="__main__":print(json.dumps(replay(),ensure_ascii=True,sort_keys=True,indent=2))
