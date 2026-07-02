"""XMI / XML serialization (stdlib ``xml.sax`` backend)."""

from emf.resource.resource import INSTANCE_FACTORY_REGISTRY
from emf.serialization.xmi.xml_handler import XMIHandler, XMLHandler
from emf.serialization.xmi.xml_helper import XMLHelper
from emf.serialization.xmi.xml_load import XMILoad, XMLLoad
from emf.serialization.xmi.xml_resource import (
    XMIResource,
    XMIResourceFactory,
    XMLResource,
    XMLResourceFactory,
)
from emf.serialization.xmi.xml_save import XMISave, XMLSave

__all__ = [
    "XMLResource",
    "XMIResource",
    "XMLResourceFactory",
    "XMIResourceFactory",
    "XMLSave",
    "XMISave",
    "XMLLoad",
    "XMILoad",
    "XMLHelper",
    "XMLHandler",
    "XMIHandler",
]

# Auto-register .xmi / .ecore (XMI) and .xml (XML) extension factories.
_ext = INSTANCE_FACTORY_REGISTRY.get_extension_to_factory_map()
for _name in ("xmi", "ecore"):
    if _name not in _ext:
        _ext[_name] = XMIResourceFactory()
if "xml" not in _ext:
    _ext["xml"] = XMLResourceFactory()
