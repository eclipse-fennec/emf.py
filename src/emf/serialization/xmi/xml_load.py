"""XMLLoad — drive the stdlib SAX parser and feed :class:`XMLHandler`.

Mirrors ``src/xmi/XMLLoad.ts`` (which uses the JS ``sax`` package). Here the
stdlib ``xml.sax`` namespace parser is bridged to the handler's
``start_element``/``end_element``/``characters``/``start_prefix_mapping`` API.
"""

from __future__ import annotations

import io
import xml.sax
from typing import TYPE_CHECKING, Any
from xml.sax.handler import ContentHandler, feature_namespace_prefixes, feature_namespaces

from emf.serialization.xmi.xml_handler import AttributesImpl, XMIHandler, XMLHandler
from emf.serialization.xmi.xml_helper import XMLHelper

if TYPE_CHECKING:
    from emf.resource.resource import Resource


class _SaxBridge(ContentHandler):
    """Translates stdlib SAX namespace events into XMLHandler calls."""

    def __init__(self, handler: XMLHandler, helper: XMLHelper) -> None:
        super().__init__()
        self._handler = handler

    def startPrefixMapping(self, prefix: str | None, uri: str) -> None:  # noqa: N802
        self._handler.start_prefix_mapping(prefix or "", uri)

    def startElementNS(self, name: tuple[str | None, str], qname: str | None, attrs: Any) -> None:  # noqa: N802
        uri, local = name
        attributes = AttributesImpl()
        for attr_name in attrs.getNames():
            a_uri, a_local = attr_name
            value = attrs.getValue(attr_name)
            try:
                a_qname = attrs.getQNameByName(attr_name)
            except (KeyError, ValueError):
                a_qname = a_local
            attributes.add(a_qname, a_local, a_uri or "", value)
        self._handler.start_element(uri or "", local, qname or local, attributes)

    def endElementNS(self, name: tuple[str | None, str], qname: str | None) -> None:  # noqa: N802
        uri, local = name
        self._handler.end_element(uri or "", local, qname or local)

    def characters(self, content: str) -> None:
        if content.strip():
            self._handler.characters(content)


class XMLLoad:
    """Parses an XML string into a resource."""

    def __init__(self, helper: XMLHelper | None = None) -> None:
        self.helper = helper or XMLHelper()

    def load(
        self, resource: Resource, xml_string: str, options: dict[str, Any] | None = None
    ) -> None:
        handler = self._make_handler(resource, options or {})
        bridge = _SaxBridge(handler, self.helper)
        parser = xml.sax.make_parser()
        parser.setFeature(feature_namespaces, True)
        try:
            parser.setFeature(feature_namespace_prefixes, True)
        except Exception:  # noqa: BLE001 - some parsers reject prefixes feature
            pass
        parser.setContentHandler(bridge)
        try:
            parser.parse(io.BytesIO(xml_string.encode("utf-8")))
        except xml.sax.SAXParseException as exc:
            resource.get_errors().append({"message": f"XML parse error: {exc}"})
            return
        handler.end_document()
        for message in handler.get_errors():
            resource.get_errors().append({"message": message})

    def _make_handler(self, resource: Resource, options: dict[str, Any]) -> XMLHandler:
        return XMLHandler(resource, self.helper, options)


class XMILoad(XMLLoad):
    """XMI-specific loader."""

    def _make_handler(self, resource: Resource, options: dict[str, Any]) -> XMLHandler:
        return XMIHandler(resource, self.helper, options)
