"""Synthetic Python tokenizer configuration round-trip and ID identity checks."""
import itertools
import json

PAIRS=(("lower","FOO","foo"),("nfc","é","e\u0301"),("nfkc","Ａ","A"))
TAIL=("tailmarker","endmarker")


def declarations(doc):
    return [(r["id"],r["content"],r["normalized"],r["single_word"],r["lstrip"],r["rstrip"],r["special"])
            for r in json.loads(doc)["added_tokens"]]


def encoder(t):
    # v1 compiles a configuration into a distinct encoding object.
    return t.compile() if hasattr(t,"compile") else t


def replay():
    import tokenizers
    from tokenizers import Tokenizer,models,normalizers,pre_tokenizers
    make={"lower":normalizers.Lowercase,"nfc":normalizers.NFC,"nfkc":normalizers.NFKC}
    rows=[]
    for (norm,p,q),reverse,flags in itertools.product(PAIRS,(False,True),((True,True),(False,False),(True,False),(False,True))):
        pair=(q,p) if reverse else (p,q)
        words=(*pair,*TAIL)
        t=Tokenizer(models.WordLevel({"[UNK]":0,"a":1,"b":2},unk_token="[UNK]"))
        t.normalizer=make[norm]()
        t.pre_tokenizer=pre_tokenizers.Whitespace()
        config=json.loads(t.to_str())
        config["added_tokens"]=[dict(id=i+3,content=w,normalized=f,single_word=False,lstrip=False,rstrip=False,special=False)
                                for i,(w,f) in enumerate(zip(words,(*flags,True,True)))]
        raw=json.dumps(config,ensure_ascii=False)
        original=Tokenizer.from_str(raw)
        encoded=encoder(original)
        queries=list(words)+[" ".join(words)]
        before=[encoded.encode(s,add_special_tokens=False).ids for s in queries]
        exported=original.to_str()
        restored=encoder(Tokenizer.from_str(exported))
        after=[restored.encode(s,add_special_tokens=False).ids for s in queries]
        rows.append({"normalizer":norm,"reversed":reverse,"flags":list(flags),"queries":queries,
                     "declarations_match":declarations(raw)==declarations(exported),
                     "before":before,"after":after,"encoding_match":before==after,
                     "tail_match":before[2:4]==after[2:4]==[[5],[6]]})
    return {"tokenizers":tokenizers.__version__,"rows":rows,
            "summary":{"cases":len(rows),"encoding_matches":sum(x["encoding_match"] for x in rows),
                       "declaration_matches":sum(x["declarations_match"] for x in rows),
                       "tail_matches":sum(x["tail_match"] for x in rows)}}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2,ensure_ascii=False))
