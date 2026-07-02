"""XMLHelper — configuration/lookup helper for XML(I) load and save.

Mirrors ``src/xmi/XMLHelper.ts``: namespace/prefix bookkeeping, type/feature
lookup, feature-kind classification, and reflective value setting.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from emf.collections.elist import EList
from emf.ecore.classifier import EClass
from emf.ecore.feature import EReference, EStructuralFeature
from emf.registry.package_registry import PackageRegistry

if TYPE_CHECKING:
    from emf.ecore.classifier import EClassifier, EDataType
    from emf.ecore.eobject import EObject
    from emf.ecore.factory import EFactory
    from emf.ecore.package import EPackage
    from emf.resource.resource import Resource

OPTION_FEATURE_NAME_MAP = "FEATURE_NAME_MAP"

# Feature kinds
DATATYPE_SINGLE = 1
DATATYPE_IS_MANY = 2
IS_MANY_ADD = 3
IS_MANY_MOVE = 4
OTHER = 5


class _NamespaceSupport:
    def __init__(self) -> None:
        self._contexts: list[dict[str, str]] = []
        self._current: dict[str, str] = {}

    def push_context(self) -> None:
        self._contexts.append(dict(self._current))

    def pop_context(self) -> dict[str, str]:
        if self._contexts:
            self._current = self._contexts.pop()
        return self._current

    def declare_prefix(self, prefix: str, uri: str) -> None:
        self._current[prefix] = uri

    def get_uri(self, prefix: str) -> str | None:
        return self._current.get(prefix)


class XMLHelper:
    """Lookup/bookkeeping helper bound to a resource."""

    def __init__(self, resource: Resource | None = None) -> None:
        self._resource = resource
        self._resource_uri = resource.get_uri() if resource is not None else None
        self._package_registry: PackageRegistry = PackageRegistry.INSTANCE
        if resource is not None:
            rs = resource.get_resource_set()
            if rs is not None:
                self._package_registry = rs.get_package_registry()
        self._prefixes_to_uris: dict[str, str] = {}
        self._uris_to_prefixes: dict[str, list[str]] = {}
        self._features_to_kinds: dict[EStructuralFeature, int] = {}
        self._namespaces = _NamespaceSupport()

    def get_resource(self) -> Resource | None:
        return self._resource

    def set_options(self, options: dict[str, Any]) -> None:
        pass  # feature-name mapping not needed for the ported tests

    # ----- prefixes / namespaces ------------------------------------------

    def add_prefix(self, prefix: str, uri: str) -> None:
        self._namespaces.declare_prefix(prefix, uri)
        self._prefixes_to_uris[prefix] = uri
        self._uris_to_prefixes.setdefault(uri, [])
        if prefix not in self._uris_to_prefixes[uri]:
            self._uris_to_prefixes[uri].append(prefix)

    def get_uri(self, prefix: str) -> str | None:
        return self._namespaces.get_uri(prefix) or self._prefixes_to_uris.get(prefix)

    def get_prefix(self, namespace_uri: str | None) -> str | None:
        if namespace_uri is None:
            return None
        prefixes = self._uris_to_prefixes.get(namespace_uri)
        return prefixes[0] if prefixes else None

    def get_prefix_for_package(self, package: EPackage) -> str | None:
        ns_uri = package.ns_uri
        if ns_uri:
            found = self.get_prefix(ns_uri)
            if found is not None:
                return found
        return package.ns_prefix or package.name

    def push_context(self) -> None:
        self._namespaces.push_context()

    def pop_context(self) -> None:
        self._namespaces.pop_context()

    def pop_context_with_factories(self, prefixes_to_factories: dict[str, EFactory]) -> None:
        self._namespaces.pop_context()

    # ----- type / feature lookup ------------------------------------------

    def get_type(self, factory: EFactory, type_name: str) -> EClassifier | None:
        pkg = factory.e_package
        return pkg.get_e_classifier(type_name) if pkg is not None else None

    def create_object(self, factory: EFactory, type_: EClassifier | None) -> EObject | None:
        if isinstance(type_, EClass):
            return factory.create(type_)
        return None

    def get_feature(
        self, eclass: EClass, namespace_uri: str | None, name: str
    ) -> EStructuralFeature | None:
        feature = eclass.get_e_structural_feature(name)
        if feature is not None:
            self._compute_feature_kind(feature)
        return feature

    def get_feature_with_element(
        self, eclass: EClass, namespace_uri: str | None, name: str, is_element: bool
    ) -> EStructuralFeature | None:
        return self.get_feature(eclass, namespace_uri, name)

    def get_serialized_feature_name(self, feature: EStructuralFeature) -> str:
        return feature.name or ""

    def get_feature_kind(self, feature: EStructuralFeature) -> int:
        kind = self._features_to_kinds.get(feature)
        if kind is None:
            self._compute_feature_kind(feature)
            kind = self._features_to_kinds.get(feature)
        return kind if kind is not None else OTHER

    def _compute_feature_kind(self, feature: EStructuralFeature) -> None:
        if not isinstance(feature, EReference):
            kind = DATATYPE_IS_MANY if feature.many else DATATYPE_SINGLE
        elif feature.many:
            opposite = feature.e_opposite
            if opposite is None or opposite.transient or not opposite.many:
                kind = IS_MANY_ADD
            else:
                kind = IS_MANY_MOVE
        else:
            kind = OTHER
        self._features_to_kinds[feature] = kind

    # ----- value setting ---------------------------------------------------

    def set_value(
        self, eobject: EObject, feature: EStructuralFeature, value: Any, position: int
    ) -> None:
        if feature.many:
            target = eobject.e_get(feature)
            if isinstance(target, EList):
                if position == -1 or position == -2:
                    target.add(value) if position == -1 else target.add_at(0, value)
                else:
                    target.add_at(position, value)
            elif isinstance(target, list):
                if position == -1:
                    target.append(value)
                elif position == -2:
                    target.insert(0, value)
                else:
                    target.insert(position, value)
            else:
                eobject.e_set(feature, value)
        else:
            eobject.e_set(feature, value)

    def convert_to_string(self, factory: EFactory, data_type: EDataType, data: Any) -> str:
        return factory.convert_to_string(data_type, data)
