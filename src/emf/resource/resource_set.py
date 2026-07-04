"""ResourceSet — a collection of related resources, plus URI conversion.

Mirrors ``src/ResourceSet.ts`` and ``src/runtime/BasicResourceSet.ts``. The
resource set's package registry delegates to the global
:class:`~emf.registry.package_registry.PackageRegistry` and can resolve external
references (e.g. ``http://…/Ecore#//EString``) by wrapping a registered package
in a :class:`SyntheticPackageResource`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

from emf.collections.elist import EList
from emf.registry.package_registry import PackageRegistry
from emf.resource.basic_resource import BasicResource
from emf.resource.resource import INSTANCE_FACTORY_REGISTRY, Resource, ResourceFactoryRegistry
from emf.resource.uri import URI

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.ecore.package import EPackage


def resolve_name_path(container: EObject, segments: list[str]) -> EObject | None:
    """Walk ``segments`` as successive named children of ``container``.

    Generalizes across packages (subpackages/classifiers), classes (structural
    features/operations), and enums (literals) by matching each segment
    against ``child.name`` over ``current.e_contents()`` — the same containment
    walk :meth:`BasicResource.get_e_object` already uses for real resources.
    """
    current: EObject | None = container
    for segment in segments:
        if current is None:
            return None
        found = None
        for child in current.e_contents():
            if getattr(child, "name", None) == segment:
                found = child
                break
        current = found
    return current


def _metamodel_container(obj: Any) -> Any:
    """Walk up one level in the metamodel containment hierarchy."""
    for attr in ("e_containing_class", "e_enum", "e_package", "e_super_package"):
        parent = getattr(obj, attr, None)
        if parent is not None:
            return parent
    return None


class URIConverter(ABC):
    """Normalizes URIs (stream/IO operations land with the serialization phases)."""

    @abstractmethod
    def normalize(self, uri: URI) -> URI: ...

    @abstractmethod
    def get_uri_map(self) -> dict[URI, URI]: ...


class DefaultURIConverter(URIConverter):
    def __init__(self) -> None:
        self._uri_map: dict[URI, URI] = {}

    def normalize(self, uri: URI) -> URI:
        uri_str = str(uri)
        for source, target in self._uri_map.items():
            source_str = str(source)
            if uri_str.startswith(source_str):
                return URI.create_uri(str(target) + uri_str[len(source_str) :])
        return uri

    def get_uri_map(self) -> dict[URI, URI]:
        return self._uri_map


class _DelegatingPackageRegistry(PackageRegistry):
    """A resource-set registry that falls back to the global registry."""

    def get_e_package(self, ns_uri: str) -> EPackage | None:
        local = self._packages.get(ns_uri)
        if local is not None:
            return local
        return PackageRegistry.INSTANCE.get_e_package(ns_uri)

    def has(self, ns_uri: str) -> bool:
        return ns_uri in self._packages or PackageRegistry.INSTANCE.has(ns_uri)

    def __contains__(self, ns_uri: str) -> bool:
        return self.has(ns_uri)


class ResourceSet(ABC):
    """A collection of related persistent documents."""

    @abstractmethod
    def get_resources(self) -> list[Resource]: ...

    @abstractmethod
    def get_resource(self, uri: URI, load_on_demand: bool) -> Resource | None: ...

    @abstractmethod
    def create_resource(self, uri: URI) -> Resource: ...

    @abstractmethod
    def get_e_object(self, uri: URI, load_on_demand: bool) -> EObject | None: ...

    @abstractmethod
    def get_package_registry(self) -> PackageRegistry: ...

    @abstractmethod
    def get_resource_factory_registry(self) -> ResourceFactoryRegistry: ...

    @abstractmethod
    def get_uri_converter(self) -> URIConverter: ...


class BasicResourceSet(ResourceSet):
    """The default resource set implementation."""

    def __init__(
        self,
        package_registry: PackageRegistry | None = None,
        factory_registry: ResourceFactoryRegistry | None = None,
    ) -> None:
        self._resources: list[Resource] = []
        self._package_registry = package_registry or _DelegatingPackageRegistry()
        self._resource_factory_registry = factory_registry or INSTANCE_FACTORY_REGISTRY
        self._uri_converter: URIConverter = DefaultURIConverter()

    def get_resources(self) -> list[Resource]:
        return self._resources

    def get_resource(self, uri: URI, load_on_demand: bool) -> Resource | None:
        uri_str = str(uri)
        for resource in self._resources:
            res_uri = resource.get_uri()
            if res_uri is not None and str(res_uri) == uri_str:
                return resource

        delegated = self._delegated_get_resource(uri, load_on_demand)
        if delegated is not None:
            return delegated

        if not load_on_demand:
            return None

        resource = self.create_resource(uri)
        resource.load()
        return resource

    def _delegated_get_resource(self, uri: URI, load_on_demand: bool) -> Resource | None:
        package = self._package_registry.get_e_package(str(uri))
        if package is not None:
            real = self._find_resource_containing(package)
            if real is not None:
                return real
            return self._create_synthetic_resource_for_package(package, uri)
        return None

    def _find_resource_containing(self, package: EPackage) -> Resource | None:
        """Prefer a real, already-tracked resource that holds ``package``.

        A real :class:`BasicResource` resolves fragments via full containment
        traversal (see ``get_e_object``), so it must win over fabricating a
        :class:`SyntheticPackageResource` wrapper for the same package.
        """
        for resource in self._resources:
            if isinstance(resource, SyntheticPackageResource):
                continue
            if package in resource.get_contents():
                return resource
        return None

    def _create_synthetic_resource_for_package(
        self, package: EPackage, uri: URI
    ) -> Resource:
        for resource in self._resources:
            if (
                isinstance(resource, SyntheticPackageResource)
                and resource.synthetic_package is package
            ):
                return resource
        resource = SyntheticPackageResource(uri, package)
        resource.set_resource_set(self)
        self._resources.append(resource)
        return resource

    def create_resource(self, uri: URI) -> Resource:
        factory = self._resource_factory_registry.get_factory(uri)
        resource = factory.create_resource(uri) if factory is not None else BasicResource(uri)
        if hasattr(resource, "set_resource_set"):
            resource.set_resource_set(self)
        if resource not in self._resources:
            self._resources.append(resource)
        return resource

    def get_e_object(self, uri: URI, load_on_demand: bool) -> EObject | None:
        fragment = uri.fragment()
        if not fragment:
            return None
        resource_uri = URI.create_uri(str(uri).split("#")[0])
        resource = self.get_resource(resource_uri, load_on_demand)
        if resource is None:
            return None
        return resource.get_e_object(fragment)

    def get_package_registry(self) -> PackageRegistry:
        return self._package_registry

    def set_package_registry(self, registry: PackageRegistry) -> None:
        self._package_registry = registry

    def get_resource_factory_registry(self) -> ResourceFactoryRegistry:
        return self._resource_factory_registry

    def set_resource_factory_registry(self, registry: ResourceFactoryRegistry) -> None:
        self._resource_factory_registry = registry

    def get_uri_converter(self) -> URIConverter:
        return self._uri_converter

    def set_uri_converter(self, converter: URIConverter) -> None:
        self._uri_converter = converter


class SyntheticPackageResource(Resource):
    """Wraps a registered EPackage so its classifiers resolve via ``//Name``."""

    def __init__(self, uri: URI, package: EPackage) -> None:
        self._uri: URI | None = uri
        self._resource_set: ResourceSet | None = None
        self.synthetic_package = package
        self._contents: EList[EObject] = EList()
        self._contents.add(package)

    def get_resource_set(self) -> ResourceSet | None:
        return self._resource_set

    def set_resource_set(self, resource_set: ResourceSet | None) -> None:
        self._resource_set = resource_set

    def get_uri(self) -> URI | None:
        return self._uri

    def set_uri(self, uri: URI | None) -> None:
        if uri is not None:
            self._uri = uri

    def get_contents(self) -> EList[EObject]:
        return self._contents

    def get_all_contents(self) -> Iterator[EObject]:
        return iter(self._contents.to_array())

    def get_e_object(self, uri_fragment: str) -> EObject | None:
        path = uri_fragment.lstrip("/")
        if not path:
            return self.synthetic_package
        return resolve_name_path(self.synthetic_package, path.split("/"))

    def get_uri_fragment(self, e_object: EObject) -> str:
        if e_object is self.synthetic_package:
            return "/"
        segments: list[str] = []
        current: Any = e_object
        while current is not None and current is not self.synthetic_package:
            segments.append(getattr(current, "name", None) or "")
            parent = _metamodel_container(current)
            current = parent
        if current is not self.synthetic_package:
            return ""
        segments.reverse()
        return "//" + "/".join(segments)

    def save(self, options: dict[str, Any] | None = None) -> None:
        pass

    def load(self, options: dict[str, Any] | None = None) -> None:
        pass

    def is_loaded(self) -> bool:
        return True

    def unload(self) -> None:
        pass

    def is_modified(self) -> bool:
        return False

    def set_modified(self, modified: bool) -> None:
        pass

    def get_errors(self) -> list[dict[str, Any]]:
        return []

    def get_warnings(self) -> list[dict[str, Any]]:
        return []
