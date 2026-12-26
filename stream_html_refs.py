"""Strict streaming decode of already-separated text with explicit semicolon references.

Not an HTML tokenizer, parser, attribute decoder or sanitizer. Output is
provisional until finish succeeds; only a trusted, bounded reference subset
is supported.
"""
import html
from html.entities import html5
import json
import re
import sys

_NUMERIC=re.compile(r"(?:#[0-9]{1,8}|#[xX][0-9a-fA-F]{1,8});\Z")


class ReferenceDecoder:
    def __init__(self):
        self.pending=None
        self.closed=False
        self.failed=False

    def _reject(self):
        self.failed=True
        raise ValueError("unsupported or incomplete explicit HTML character reference")

    def write(self,text):
        if self.closed or self.failed:
            raise ValueError("decoder is closed or failed")
        if not isinstance(text,str):
            self._reject()
        out=[]
        for char in text:
            if self.pending is None:
                if char=="&":
                    self.pending=""
                else:
                    out.append(char)
                continue
            if char==";":
                value=self.pending+";"
                if value in html5:
                    out.append(html5[value])
                elif _NUMERIC.fullmatch(value):
                    out.append(html.unescape("&"+value))
                else:
                    self._reject()
                self.pending=None
            elif (char.isascii() and (char.isalnum() or char=="#")
                  and len(self.pending)<31):
                self.pending+=char
            else:
                self._reject()
        return "".join(out)

    def finish(self):
        if self.closed or self.failed:
            raise ValueError("decoder is closed or failed")
        if self.pending is not None:
            self._reject()
        self.closed=True
        return ""


def reference_replay():
    tests=naive_wrong=stream_wrong=0
    names=sorted(n for n in html5 if n.endswith(";"))
    for name in names:
        raw="&"+name;approved=html.unescape(raw)
        for k in range(1,len(raw)):
            pieces=(raw[:k],raw[k:])
            naive="".join(map(html.unescape,pieces))
            d=ReferenceDecoder()
            observed="".join(d.write(piece) for piece in pieces)+d.finish()
            tests+=1
            naive_wrong+=naive!=approved
            stream_wrong+=observed!=approved
    return {"python":sys.version.split()[0],"named_references":len(names),
            "two_chunk_partitions":tests,"independent_unescape_wrong":naive_wrong,
            "strict_stream_wrong":stream_wrong}


if __name__=="__main__":
    print(json.dumps(reference_replay(),indent=2))
