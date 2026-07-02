"""XMLResource / XMIResource — resources persisting in XML/XMI.

Mirrors ``src/xmi/XMLResource.ts``. ``save``/``load`` round-trip via
``save_to_string``/``load_from_string`` (synchronous, like the rest of EMFPy).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from emf.resource.basic_resource import BasicResource
from emf.resource.resource import ResourceFactory
from emf.serialization.xmi.xml_helper import XMLHelper
from emf.serialization.xmi.xml_load import XMILoad, XMLLoad
from emf.serialization.xmi.xml_save import XMISave, XMLSave

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.resource.resource import Resource
    from emf.resource.uri import URI


class XMLResource(BasicResource):
    """A resource that loads/saves in XML format."""

    def __init__(self, uri: URI | None = None) -> None:
        super().__init__(uri)
        self._id_to_eobject: dict[str, EObject] = {}
        self._eobject_to_id: dict[int, str] = {}
        self._xml_helper = XMLHelper(self)

    def get_e_object(self, uri_fragment: str) -> EObject | None:
        by_id = self._id_to_eobject.get(uri_fragment)
        if by_id is not None:
            return by_id
        return super().get_e_object(uri_fragment)

    def get_uri_fragment(self, e_object: EObject) -> str:
        existing = self._eobject_to_id.get(id(e_object))
        if existing is not None:
            return existing
        return super().get_uri_fragment(e_object)

    def set_id(self, e_object: EObject, id_value: str) -> None:
        if id_value:
            self._id_to_eobject[id_value] = e_object
            self._eobject_to_id[id(e_object)] = id_value

    def get_id(self, e_object: EObject) -> str | None:
        return self._eobject_to_id.get(id(e_object))

    def _clear_id_maps(self) -> None:
        self._id_to_eobject.clear()
        self._eobject_to_id.clear()

    def load_from_string(self, xml_string: str, options: dict[str, Any] | None = None) -> None:
        self._clear_id_maps()
        self._create_xml_load().load(self, xml_string, options or {})
        self._loaded = True

    def save_to_string(self, options: dict[str, Any] | None = None) -> str:
        return self._create_xml_save().save(self, options or {})

    def _create_xml_load(self) -> XMLLoad:
        return XMLLoad(self._xml_helper)

    def _create_xml_save(self) -> XMLSave:
        return XMLSave(self._xml_helper)

    def unload(self) -> None:
        super().unload()
        self._clear_id_maps()


class XMIResource(XMLResource):
    """A resource that loads/saves in XMI format."""

    def _create_xml_load(self) -> XMLLoad:
        return XMILoad(self._xml_helper)

    def _create_xml_save(self) -> XMLSave:
        return XMISave(self._xml_helper)


class XMLResourceFactory(ResourceFactory):
    def create_resource(self, uri: URI) -> Resource:
        return XMLResource(uri)


class XMIResourceFactory(ResourceFactory):
    def create_resource(self, uri: URI) -> Resource:
        return XMIResource(uri)
