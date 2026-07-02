"""Resource — a persistent document, plus the resource-factory registry.

Mirrors ``src/Resource.ts``. ``save``/``load`` are synchronous here (the TS
reference returns Promises); the actual serialization backends arrive in
Phases 5 (JSON) and 6 (XMI).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from emf.collections.elist import EList
    from emf.ecore.eobject import EObject
    from emf.resource.resource_set import ResourceSet
    from emf.resource.uri import URI


class Resource(ABC):
    """A persistent document, typically contained by a resource set."""

    @abstractmethod
    def get_resource_set(self) -> ResourceSet | None: ...

    @abstractmethod
    def get_uri(self) -> URI | None: ...

    @abstractmethod
    def set_uri(self, uri: URI | None) -> None: ...

    @abstractmethod
    def get_contents(self) -> EList[EObject]: ...

    @abstractmethod
    def get_all_contents(self) -> Iterator[EObject]: ...

    @abstractmethod
    def get_e_object(self, uri_fragment: str) -> EObject | None: ...

    @abstractmethod
    def get_uri_fragment(self, e_object: EObject) -> str: ...

    @abstractmethod
    def save(self, options: dict[str, Any] | None = None) -> None: ...

    @abstractmethod
    def load(self, options: dict[str, Any] | None = None) -> None: ...

    @abstractmethod
    def is_loaded(self) -> bool: ...

    @abstractmethod
    def unload(self) -> None: ...

    @abstractmethod
    def is_modified(self) -> bool: ...

    @abstractmethod
    def set_modified(self, modified: bool) -> None: ...

    @abstractmethod
    def get_errors(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def get_warnings(self) -> list[dict[str, Any]]: ...


class ResourceFactory(ABC):
    """Creates resources for a given URI."""

    @abstractmethod
    def create_resource(self, uri: URI) -> Resource: ...


class ResourceFactoryRegistry:
    """Maps protocol scheme / file extension / content type to a factory."""

    def __init__(self) -> None:
        self._extension_map: dict[str, ResourceFactory] = {}
        self._protocol_map: dict[str, ResourceFactory] = {}
        self._content_type_map: dict[str, ResourceFactory] = {}

    def get_factory(self, uri: URI) -> ResourceFactory | None:
        protocol = uri.scheme()
        if protocol and protocol in self._protocol_map:
            return self._protocol_map[protocol]
        extension = uri.file_extension()
        if extension and extension in self._extension_map:
            return self._extension_map[extension]
        return None

    def get_extension_to_factory_map(self) -> dict[str, ResourceFactory]:
        return self._extension_map

    def get_protocol_to_factory_map(self) -> dict[str, ResourceFactory]:
        return self._protocol_map

    def get_content_type_to_factory_map(self) -> dict[str, ResourceFactory]:
        return self._content_type_map


#: The global resource-factory registry (``Resource.Factory.Registry.INSTANCE``).
INSTANCE_FACTORY_REGISTRY = ResourceFactoryRegistry()
