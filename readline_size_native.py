"""Actual text files, StringIO and unittest.mock_open over invented strings."""
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import mock_open
from readline_size_receipt import review,expected

def replay():
    sources=['hello\nworld\n','甲😀乙\n终','a\r\nb\r\n','\n\nabc','no newline','']
    sequences=[[('readline',2),('readline',2),('readline',-1),('read',-1)],
               [('readline',0),('readline',1),('read',2),('readline',-1),('read',-1)],
               [('readline',99),('readline',-1),('readline',-1)],
               [('read',1),('readline',1),('read',0),('readline',-1)],
               [('readline',-1),('readline',-1),('read',-1)]]
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        file=Path(d)/'text.txt'
        for src in sources:
            raw=src.encode('utf8');file.write_bytes(raw)
            for seq in sequences:
                calls=[{'operation':op,'size':size} for op,size in seq]
                def capture(handle):return [getattr(handle,c['operation'])(c['size']) for c in calls]
                with file.open(encoding='utf8',newline='\n') as f:real=capture(f)
                stream=capture(io.StringIO(src,newline='\n'))
                mock=capture(mock_open(read_data=src)())
                assert real==stream==expected(src,calls)
                r=review(src,calls,mock)
                rows.append({'source':src,'calls':calls,'actual_file':real,'mock':mock,'review':r})
            assert file.read_bytes()==raw
    return {'python':sys.version.split()[0],'rows':rows}
if __name__=='__main__':print(json.dumps(replay(),indent=2))
