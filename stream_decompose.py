"""Bounded retained carry for exact streaming NFD/NFKD over scalar text chunks."""
import unicodedata as ud
import re

_ASCII_RUNS=re.compile(r"[\x00-\x7f]+|[^\x00-\x7f]+")


class CarryBudgetExceeded(ValueError):
    """A nonstarter run exceeded the declared carry limit."""


class DecompositionStream:
    def __init__(self, form="NFD", max_nonstarters=4096):
        if form not in ("NFD","NFKD") or type(max_nonstarters) is not int or max_nonstarters<0:
            raise ValueError("expected NFD/NFKD and a nonnegative carry budget")
        self.form=form
        self.max_nonstarters=max_nonstarters
        self.pending=[]
        self.max_pending=0
        self.closed=False

    def _flush(self):
        # Python sort is stable: equal canonical classes retain input order.
        out="".join(sorted(self.pending,key=ud.combining))
        self.pending.clear()
        return out

    def feed(self, chunk):
        if self.closed: raise ValueError("stream already finished or failed")
        if not isinstance(chunk,str): raise TypeError("expected scalar text")
        if not chunk:return ""
        # ASCII scalars are unchanged by NFD/NFKD and all have combining
        # class zero. The first one flushes any retained nonstarter run.
        if chunk.isascii():return self._flush()+chunk if self.pending else chunk
        out=[]
        try:
            for match in _ASCII_RUNS.finditer(chunk):
                run=match.group()
                if run.isascii():
                    if self.pending:out.append(self._flush())
                    out.append(run)
                    continue
                for cp in run:
                    if 0xD800<=ord(cp)<=0xDFFF: raise ValueError("isolated surrogate")
                    for char in ud.normalize(self.form,cp):
                        if ud.combining(char)==0:
                            out.append(self._flush())
                            out.append(char)
                        else:
                            if len(self.pending)>=self.max_nonstarters:
                                raise CarryBudgetExceeded("decomposed nonstarter carry exceeds budget")
                            self.pending.append(char)
                            self.max_pending=max(self.max_pending,len(self.pending))
        except ValueError:
            self.closed=True
            self.pending.clear()
            raise
        return "".join(out)

    def finish(self):
        if self.closed: raise ValueError("stream already finished or failed")
        self.closed=True
        return self._flush()
