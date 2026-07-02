"""JSONResource — a Resource that persists in emfjson-compatible JSON.

Mirrors ``src/json/JSONResource.ts``. Adds an explicit id ↔ object map on top of
:class:`~emf.resource.basic_resource.BasicResource`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from emf.resource.basic_resource import BasicResource
from emf.resource.resource import ResourceFactory
from emf.serialization.json.json_load import JSONLoad
from emf.serialization.json.json_save import JSONSave

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.resource.resource import Resource
    from emf.resource.uri import URI


class JSONResource(BasicResource):
    """A resource whose load/save use the emfjson JSON format."""

    def __init__(self, uri: URI | None = None) -> None:
        super().__init__(uri)
        self._id_to_eobject: dict[str, EObject] = {}
        self._eobject_to_id: dict[int, str] = {}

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

    def load_from_string(self, json_string: str, options: dict[str, Any] | None = None) -> None:
        self._clear_id_maps()
        loader = self._create_json_load()
        loader.load(self, json_string, options or {})
        for message in loader.get_errors():
            self._errors.append({"message": message})
        self._loaded = True

    def save_to_string(self, options: dict[str, Any] | None = None) -> str:
        saver = self._create_json_save()
        return saver.save(self, options or {})

    def _create_json_load(self) -> JSONLoad:
        return JSONLoad()

    def _create_json_save(self) -> JSONSave:
        return JSONSave()

    def unload(self) -> None:
        super().unload()
        self._clear_id_maps()


class JSONResourceFactory(ResourceFactory):
    """Creates :class:`JSONResource` instances."""

    def create_resource(self, uri: URI) -> Resource:
        return JSONResource(uri)
