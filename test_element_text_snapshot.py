import unittest
from xml.etree import ElementTree as ET
from element_text_snapshot import shallow_snapshot,text_snapshot

class SnapshotTest(unittest.TestCase):
    def test_text_and_tail(self):
        for which in ("text","tail"):
            b=ET.TreeBuilder()
            root=b.start("root",{"name":"root"})
            if which=="tail":target=b.start("child",{});b.end("child")
            else:target=root
            b.data("旧");b.data("🙂");b.comment("checkpoint")
            snap=shallow_snapshot(target)
            b.data("new");b.pi("mark","next")
            b.data("end");b.comment("finish")
            b.end("root");b.close()
            self.assertEqual(getattr(snap,which),"旧🙂")
            self.assertEqual(getattr(target,which),"旧🙂newend")
    def test_shallow_not_recursive(self):
        el=ET.Element("r",{"id":"old"})
        child=ET.SubElement(el,"c");child.text="old";el.text="original"
        snap=shallow_snapshot(el);el.text="changed";child.text="mutated"
        self.assertEqual(text_snapshot(snap),("original",None))
        self.assertIs(snap[0],child)
        self.assertEqual(snap[0].text,"mutated")
    def test_initial_values_and_type(self):
        el=ET.Element("e");self.assertEqual(text_snapshot(el),(None,None))
        el.text="";el.tail="";copy=shallow_snapshot(el)
        self.assertEqual(text_snapshot(copy),("",""))
        with self.assertRaises(TypeError):text_snapshot({"text":"x"})
