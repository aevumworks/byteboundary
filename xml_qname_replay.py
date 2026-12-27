"""Native ElementTree canonicalization controls on invented schema-instance XML."""
import json
from xml.etree import ElementTree as ET
from xml_qname_receipt import compare, XSI

ORIGINAL=b'<r:root xmlns:r="urn:doc" xmlns:t="urn:doc" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:type="t:Item">test</r:root>'
ATTRIBUTE="{"+XSI+"}type"
XSD=b'''<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:d="urn:doc" targetNamespace="urn:doc" elementFormDefault="qualified">
<xs:simpleType name="Item"><xs:restriction base="xs:string"/></xs:simpleType>
<xs:simpleType name="Other"><xs:restriction base="xs:string"/></xs:simpleType>
<xs:element name="root" type="xs:anyType"/>
</xs:schema>'''

def variants():
    return {
        "original":ORIGINAL,
        "default_canonical":ET.canonicalize(ORIGINAL).encode(),
        "prefix_rewrite":ET.canonicalize(ORIGINAL,rewrite_prefixes=True).encode(),
        "aware_canonical":ET.canonicalize(ORIGINAL,qname_aware_attrs={ATTRIBUTE}).encode(),
        "aware_rewrite":ET.canonicalize(ORIGINAL,rewrite_prefixes=True,qname_aware_attrs={ATTRIBUTE}).encode(),
        "valid_changed_type":ORIGINAL.replace(b"t:Item",b"t:Other"),
    }

def replay(*,schema=False):
    results={}
    if schema:
        from lxml import etree
        parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False)
        validator=etree.XMLSchema(etree.fromstring(XSD,parser))
    for name,data in variants().items():
        ET.fromstring(data)
        receipt=compare(ORIGINAL,data)
        row={"xml_parse_ok":True,"qname_receipt_matches":receipt["matches"],"status":receipt["rows"][0]["status"]}
        if schema:
            row["schema_valid"]=validator.validate(etree.fromstring(data,parser))
        results[name]=row
    return results

if __name__=="__main__":
    import sys
    arg=sys.argv[1:]
    if arg not in ([],["--schema"]):raise SystemExit("usage: xml_qname_replay.py [--schema]")
    print(json.dumps(replay(schema=bool(arg)),indent=2))
