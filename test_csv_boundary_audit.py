import csv
import io
from itertools import combinations
import unittest
from csv_boundary_audit import assess

TEXT='id,text\r\n1,"你好\r\nworld"\r\n2,"a,b""c"\r\n3,left\u2028right\r\n4,foo\u0085bar\r\n'
RAW=TEXT.encode()
EXPECTED=[['id','text'],['1','你好\r\nworld'],['2','a,b"c'],['3','left\u2028right'],['4','foo\u0085bar']]


class ChunkSource(io.RawIOBase):
    def __init__(self,chunks):
        super().__init__()
        self.chunks=iter(chunks)
        self.pending=b""
    def readable(self):return True
    def readinto(self,buf):
        while not self.pending:
            self.pending=next(self.chunks,b"")
            if not self.pending:return 0
        n=min(len(buf),len(self.pending))
        buf[:n]=self.pending[:n]
        self.pending=self.pending[n:]
        return n


class CSVBoundaryTests(unittest.TestCase):
    def test_real_stream_all_two_cuts(self):
        total=0
        for i,j in combinations(range(1,len(RAW)),2):
            source=ChunkSource([RAW[:i],RAW[i:j],RAW[j:]])
            with io.TextIOWrapper(io.BufferedReader(source),encoding="utf-8",newline="") as stream:
                self.assertEqual(list(csv.reader(stream,strict=True)),EXPECTED)
            total+=1
        self.assertEqual(total,(len(RAW)-1)*(len(RAW)-2)//2)

    def test_line_source_results(self):
        report=assess(RAW)
        self.assertEqual(report["reference_row_count"],5)
        c=report["comparison"]
        self.assertEqual(c["universal_newlines"],{"parsed":True,"row_count":5,
           "same_shape":True,"same_rows":False,"different_cells_if_aligned":1})
        for mode in ("splitlines","splitlines_keepends"):
            self.assertEqual(c[mode]["row_count"],7)
            self.assertFalse(c[mode]["same_shape"])
        self.assertEqual(c["split_lf"]["row_count"],6)
        self.assertFalse(c["split_lf"]["same_rows"])

    def test_explicit_lf_control_and_bad_inputs(self):
        control=assess(b'id,text\n1,ordinary')
        self.assertTrue(all(x["same_rows"] for x in control["comparison"].values()))
        with self.assertRaises(UnicodeDecodeError):assess(b'\xff')
        with self.assertRaises(csv.Error):assess(b'id,text\n1,"unterminated')

    def test_streamed_alternates_match_native_materialized_oracle(self):
        from itertools import product
        def oracle(text):
            reference=list(csv.reader(io.StringIO(text,newline=""),strict=True))
            shape=[len(row) for row in reference];out={}
            for name,source in (("universal_newlines",io.StringIO(text,newline=None)),
                                ("splitlines",text.splitlines()),
                                ("splitlines_keepends",text.splitlines(keepends=True)),
                                ("split_lf",text.split("\n"))):
                try:rows=list(csv.reader(source,strict=True))
                except csv.Error:
                    out[name]={"parsed":False,"same_rows":False}
                    continue
                aligned=shape==[len(r) for r in rows]
                out[name]={"parsed":True,"row_count":len(rows),"same_shape":aligned,
                           "same_rows":rows==reference,"different_cells_if_aligned":
                           sum(a!=b for x,y in zip(reference,rows) for a,b in zip(x,y)) if aligned else None}
            return {"reference_row_count":len(reference),"reference_field_count":sum(shape),"comparison":out}
        fields=("", "a,b", 'a"b', "你好", "x\r\ny", "x\ry", "a\u2028b", "a\u0085b")
        for a,b,e in product(fields,fields,("\n","\r\n","\r")):
            f=io.StringIO(newline="")
            writer=csv.writer(f,lineterminator=e,quoting=csv.QUOTE_ALL)
            writer.writerow(["id","note"]);writer.writerow([a,b]);writer.writerow([b,a])
            for text in (f.getvalue(),f.getvalue()[:-len(e)]):
                self.assertEqual(assess(text.encode()),oracle(text))
        for text in ("","\n","\r\n","a,b\r\nc,d\n",TEXT*1000):
            self.assertEqual(assess(text.encode()),oracle(text))
