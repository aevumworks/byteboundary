"""Materialize current text and tail before a shallow ElementTree snapshot."""
import copy
from xml.etree import ElementTree as ET

def text_snapshot(element):
    """Take immutable current text/tail values at a caller-selected flush boundary."""
    if type(element) is not ET.Element:
        raise TypeError("native ElementTree Element required")
    return element.text, element.tail

def shallow_snapshot(element):
    """Current element's text/tail are stable; child Elements remain shared.

    This does not flush unseen parser input or promise a deep tree snapshot.
    Reading text/tail materializes pending internal string chunks first.
    """
    text,tail=text_snapshot(element)
    snapshot=copy.copy(element)
    # Explicit assignment also documents the two fields promised by this adapter.
    snapshot.text=text
    snapshot.tail=tail
    return snapshot
