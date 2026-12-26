"""Bounded streaming NFC/NFKC over Unicode scalar text, using native normalization."""
import unicodedata as ud
from stream_decompose import CarryBudgetExceeded


class CompositionStream:
    def __init__(self, form="NFC", max_retained_scalars=4096):
        if form not in ("NFC","NFKC") or type(max_retained_scalars) is not int or max_retained_scalars<1:
            raise ValueError("expected NFC/NFKC and positive carry budget")
        self.form=form
        self.decomposition="NFD" if form=="NFC" else "NFKD"
        self.limit=max_retained_scalars
        self.pending=[]
        self.max_pending=0
        self.closed=False

    def feed(self, chunk):
        if self.closed:raise ValueError("stream already finished or failed")
        out=[]
        try:
            if not isinstance(chunk,str):raise TypeError("expected scalar text")
            for cp in chunk:
                if 0xD800<=ord(cp)<=0xDFFF:raise ValueError("isolated surrogate")
                for char in ud.normalize(self.decomposition,cp):
                    if self.pending and ud.combining(char)==0:
                        # A class-zero scalar is not necessarily safe to split:
                        # e.g. Hangul Jamo can compose across this boundary.
                        left=ud.normalize("NFC","".join(self.pending))
                        if ud.normalize("NFC",left+char)==left+char:
                            out.append(left)
                            self.pending.clear()
                    if len(self.pending)>=self.limit:
                        raise CarryBudgetExceeded("decomposed scalar carry exceeds budget")
                    self.pending.append(char)
                    self.max_pending=max(self.max_pending,len(self.pending))
        except (ValueError,TypeError):
            self.closed=True
            self.pending.clear()
            raise
        return "".join(out)

    def finish(self):
        if self.closed:raise ValueError("stream already finished or failed")
        self.closed=True
        output=ud.normalize("NFC","".join(self.pending))
        self.pending.clear()
        return output
