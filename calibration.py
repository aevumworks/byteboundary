"""Reproduce benign chunking, BOM, and EOF cases without external files."""
import json
from math import comb
from byteboundary import scan

def report():
    cases=[
        ("ascii_control",b"A\r\nB","utf-8","replace",3),
        ("utf8_valid","A鹈🦤B".encode(),"utf-8","replace",3),
        ("literal_replacement","a\ufffdb".encode(),"utf-8","replace",2),
        ("utf8_incomplete_replace",bytes.fromhex("41 e4 b8"),"utf-8","replace",3),
        ("utf8_incomplete_strict",bytes.fromhex("41 e4 b8"),"utf-8","strict",3),
        ("utf8_future_ascii_not_eof",bytes.fromhex("41 e4 b8 42"),"utf-8","replace",3),
        ("initial_and_internal_bom","\ufeffa\ufeffb".encode(),"utf-8-sig","replace",3),
        ("utf16_astral","A🦤B".encode("utf-16-le"),"utf-16-le","replace",3),
        ("gb18030_incremental","A鹈🦤B".encode("gb18030"),"gb18030","replace",3),
    ]
    result={}
    for name,data,codec,policy,k in cases:
        result[name]=scan(data,codec,policy,k)
        if result[name]["outcomes"]["stream"]["mismatches"]:
            raise AssertionError((name,"incremental and whole baselines diverged"))
    v=result["utf8_valid"]
    good_boundaries=len("A鹈🦤B")-1
    expected=sum(comb(good_boundaries,i) for i in range(3))
    assert expected==v["outcomes"]["independent"]["matches"]
    assert result["utf8_incomplete_replace"]["outcomes"]["stream_without_eof"]["mismatches"]==4
    assert result["utf8_incomplete_strict"]["outcomes"]["stream_without_eof"]["mismatches"]==4
    assert result["utf8_future_ascii_not_eof"]["outcomes"]["stream_without_eof"]["mismatches"]==0
    return result

if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=True,sort_keys=True,indent=2))
