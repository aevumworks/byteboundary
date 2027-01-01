"""Deterministic source-only ZIP application builder."""
import argparse
from pathlib import Path
import zipfile

def build(destination):
    root=Path(__file__).resolve().parent
    entries={'__main__.py':b'from ast_batch_receipt import main\nraise SystemExit(main())\n'}
    for name in ('ast_batch_receipt.py','python_ast_receipt.py','LICENSE'):
        entries[name]=(root/name).read_bytes()
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_STORED) as z:
        for name,data in sorted(entries.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,data)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();build(a.output)
