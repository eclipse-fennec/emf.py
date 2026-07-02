"""BasicResource — the default Resource implementation.

Mirrors ``src/runtime/BasicResource.ts``. Supports XPath-style fragments
(``/0``, ``/0/1``), ID-attribute lookup, and EMF ``//Name`` named-element
navigation. ``save``/``load`` are synchronous stubs until the serialization
phases wire real backends.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

from emf.collections.elist import EList, ResourceContentsEList
from emf.notify.notifier import BasicNotifier
from emf.resource.resource import Resource

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.resource.resource_set import ResourceSet
    from emf.resource.uri import URI

_MISSING = object()


class BasicResource(Resource, BasicNotifier):
    """A persistent document holding root EObjects, addressable by fragment."""

    def __init__(self, uri: URI | None = None) -> None:
        BasicNotifier.__init__(self)
        self._uri = uri
        self._resource_set: ResourceSet | None = None
        self._contents: EList[EObject] = ResourceContentsEList(self)
        self._loaded = False
        self._modified = False
        self._errors: list[dict[str, Any]] = []
        self._warnings: list[dict[str, Any]] = []

    # ----- basic accessors -------------------------------------------------

    def get_resource_set(self) -> ResourceSet | None:
        return self._resource_set

    def set_resource_set(self, resource_set: ResourceSet | None) -> None:
        self._resource_set = resource_set
        if resource_set is not None:
            resources = resource_set.get_resources()
            if self not in resources:
                resources.append(self)

    def get_uri(self) -> URI | None:
        return self._uri

    def set_uri(self, uri: URI | None) -> None:
        self._uri = uri

    def get_contents(self) -> EList[EObject]:
        return self._contents

    def get_all_contents(self) -> Iterator[EObject]:
        for root in list(self._contents):
            yield root
            yield from root.e_all_contents()

    # ----- fragment resolution --------------------------------------------

    def get_e_object(self, uri_fragment: str) -> EObject | None:
        if uri_fragment.startswith("/"):
            all_parts = uri_fragment.split("/")
            is_double_slash = (
                len(all_parts) >= 2 and all_parts[0] == "" and all_parts[1] == ""
            )
            parts = [p for p in all_parts if p]

            if not parts:
                return self._contents.get(0) if self._contents.size() > 0 else None

            current: EObject | None = None
            start_index = 0

            if is_double_slash:
                current = self._contents.get(0) if self._contents.size() > 0 else None
                if current is None:
                    return None
                current = self._find_by_name_in_contents(current, parts[0])
                start_index = 1
                if current is None:
                    return None

            for i in range(start_index, len(parts)):
                part = parts[i]
                index = _to_int(part)
                if current is None:
                    if index is not None:
                        current = (
                            self._contents.get(index)
                            if index < self._contents.size()
                            else None
                        )
                    else:
                        current = self._find_by_name(self._contents.to_array(), part)
                        if current is None and self._contents.size() > 0:
                            current = self._find_by_name_in_contents(
                                self._contents.get(0), part
                            )
                else:
                    if index is not None:
                        children = current.e_contents()
                        current = children[index] if 0 <= index < len(children) else None
                    else:
                        current = self._navigate_by_name_or_feature(current, part)
                if current is None:
                    return None
            return current

        return self._get_e_object_by_id(uri_fragment)

    def _find_by_name_in_contents(self, container: EObject, name: str) -> EObject | None:
        return self._find_by_name(container.e_contents(), name)

    def _find_by_name(self, objects: list[EObject], name: str) -> EObject | None:
        for obj in objects:
            direct = getattr(obj, "name", _MISSING)
            if direct is not _MISSING and direct == name:
                return obj
            eclass = obj.e_class()
            if eclass is not None:
                name_feature = eclass.get_e_structural_feature("name")
                if name_feature is not None and obj.e_get(name_feature) == name:
                    return obj
        return None

    def _navigate_by_name_or_feature(self, obj: EObject, name_or_feature: str) -> EObject | None:
        by_name = self._find_by_name(obj.e_contents(), name_or_feature)
        if by_name is not None:
            return by_name
        eclass = obj.e_class()
        if eclass is not None:
            feature = eclass.get_e_structural_feature(name_or_feature)
            if feature is not None:
                value = obj.e_get(feature)
                if isinstance(value, EList | list):
                    return value[0] if len(value) > 0 else None
                if value is not None and hasattr(value, "e_class"):
                    return value  # type: ignore[no-any-return]
        return None

    def get_uri_fragment(self, e_object: EObject) -> str:
        path: list[int] = []
        current: EObject | None = e_object
        while current is not None:
            container = current.e_container()
            if container is None:
                index = self._contents.index_of(current)
                if index >= 0:
                    path.insert(0, index)
                break
            siblings = container.e_contents()
            if current in siblings:
                path.insert(0, siblings.index(current))
            current = container
        return "/" + "/".join(str(p) for p in path)

    def _get_e_object_by_id(self, id_value: str) -> EObject | None:
        for obj in self.get_all_contents():
            eclass = obj.e_class()
            if eclass is None:
                continue
            id_attr = eclass.e_id_attribute
            if id_attr is not None and obj.e_get(id_attr) == id_value:
                return obj
        return None

    # ----- load / save / lifecycle ----------------------------------------

    def save(self, options: dict[str, Any] | None = None) -> None:
        self._errors = []
        self._warnings = []
        self._modified = False

    def load(self, options: dict[str, Any] | None = None) -> None:
        self._errors = []
        self._warnings = []
        self._loaded = True

    def is_loaded(self) -> bool:
        return self._loaded

    def unload(self) -> None:
        self._contents.clear()
        self._loaded = False
        self._modified = False
        self._errors = []
        self._warnings = []

    def is_modified(self) -> bool:
        return self._modified

    def set_modified(self, modified: bool) -> None:
        self._modified = modified

    def get_errors(self) -> list[dict[str, Any]]:
        return self._errors

    def get_warnings(self) -> list[dict[str, Any]]:
        return self._warnings


def _to_int(text: str) -> int | None:
    try:
        return int(text)
    except ValueError:
        return None
