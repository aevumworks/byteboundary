"""Locate byte spans that remain separable under explicit whole-text Unicode normalization."""
import argparse,hashlib,json,re,unicodedata
from pathlib import Path

LIMIT=16384
SCALAR_LIMIT=1024
MAX_MATCHES=4096


def locate(source,query,form):
    if type(source) is not bytes or type(query) is not bytes or len(source)>LIMIT or not 0<len(query)<=1024 or form not in ('NFC','NFKC'):raise ValueError('bounded UTF-8 source/query and explicit normalization form')
    text=source.decode('utf8','strict');needle=unicodedata.normalize(form,query.decode('utf8','strict'))
    if len(text)>SCALAR_LIMIT or not needle:raise ValueError('source scalar budget or empty query')
    norm=lambda s:unicodedata.normalize(form,s)
    whole=norm(text);offsets=[0]
    for ch in text:offsets.append(offsets[-1]+len(ch.encode('utf8')))
    # Admit a cut only when independently normalizing the two sides gives
    # exactly the complete normalized string. This avoids guessing across
    # composition, reordering and compatibility expansions.
    starts={};prefix=[];suffix=[]
    for i in range(len(text)+1):
        p,s=norm(text[:i]),norm(text[i:]);prefix.append(p);suffix.append(s)
        if p+s==whole:starts.setdefault(len(p),[]).append(i)
    cursor=0;hits=0;unmapped=0;spans=[]
    while True:
        k=whole.find(needle,cursor)
        if k<0:break
        hits+=1
        if hits>MAX_MATCHES:raise ValueError('normalized hit budget')
        end=k+len(needle);valid=[]
        for i in starts.get(k,[]):
            for j in starts.get(end,[]):
                if i<j and norm(text[i:j])==needle and prefix[i]+needle+suffix[j]==whole:valid.append([offsets[i],offsets[j]])
        if len(valid)>1:raise ValueError('ambiguous original span')
        if valid:spans.extend(valid)
        else:unmapped+=1
        cursor=k+1
    return {'source_sha256':hashlib.sha256(source).hexdigest(),'query_sha256':hashlib.sha256(query).hexdigest(),'form':form,'unicode_version':unicodedata.unidata_version,'spans':spans,'normalized_hits':hits,'unmapped_hits':unmapped,'scope':'separable_normalized_whole_text_occurrences'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('query',type=Path);p.add_argument('--form',choices=['NFC','NFKC'],required=True);p.add_argument('--require-source-sha256',required=True);a=p.parse_args()
    try:
        with a.source.open('rb') as f:s=f.read(LIMIT+1)
        with a.query.open('rb') as f:q=f.read(1025)
        if not re.fullmatch('[a-f0-9]{64}',a.require_source_sha256) or hashlib.sha256(s).hexdigest()!=a.require_source_sha256:raise ValueError('source digest')
        r=locate(s,q,a.form)
    except (OSError,ValueError,UnicodeError):p.exit(2,'normalization span evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
