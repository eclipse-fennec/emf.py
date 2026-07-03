"""JSONLoad — deserialize emfjson-compatible JSON into EObject trees.

Mirrors ``src/json/JSONLoad.ts``. Cross references (``{"$ref": "..."}``) are
collected as forward references and resolved after the tree is built; unresolved
ones become :class:`~emf.resource.eproxy.EProxyImpl` proxies.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from emf.ecore.classifier import EClass, EDataType
from emf.ecore.feature import EAttribute, EReference
from emf.registry.package_registry import PackageRegistry
from emf.resource.eproxy import EProxyImpl
from emf.resource.resource_set import resolve_name_path
from emf.resource.uri import URI

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.ecore.feature import EStructuralFeature
    from emf.ecore.package import EPackage
    from emf.resource.resource import Resource


@dataclass
class _ForwardReference:
    obj: EObject
    feature: EStructuralFeature
    value: str


class JSONLoad:
    """Loads a JSON string into a resource."""

    def __init__(self) -> None:
        self._resource: Resource | None = None
        self._package_registry: PackageRegistry = PackageRegistry.INSTANCE
        self._forward_references: list[_ForwardReference] = []
        self._errors: list[str] = []

    def load(
        self, resource: Resource, json_string: str, options: dict[str, Any] | None = None
    ) -> None:
        self._resource = resource
        rs = resource.get_resource_set()
        self._package_registry = (
            rs.get_package_registry() if rs is not None else PackageRegistry.INSTANCE
        )
        self._forward_references = []
        self._errors = []

        try:
            data = json.loads(json_string)
        except ValueError as exc:
            self._error(f"Invalid JSON: {exc}")
            return

        if isinstance(data, list):
            for item in data:
                obj = self._load_object(item)
                if obj is not None:
                    resource.get_contents().add(obj)
        elif isinstance(data, dict):
            obj = self._load_object(data)
            if obj is not None:
                resource.get_contents().add(obj)

        self._handle_forward_references()

    def _load_object(
        self, data: dict[str, Any], expected_type: EClass | None = None
    ) -> EObject | None:
        eclass = self._resolve_eclass(data, expected_type)
        if eclass is None:
            self._error(f"Cannot determine type for object: {str(data)[:100]}")
            return None
        pkg = eclass.e_package
        if pkg is None:
            self._error(f"No package for class '{eclass.name}'")
            return None
        obj = pkg.e_factory_instance.create(eclass)

        for key, value in data.items():
            if key == "eClass" or value is None:
                continue
            feature = eclass.get_e_structural_feature(key)
            if feature is None:
                self._error(f"Unknown feature '{key}' for type '{eclass.name}'")
                continue
            if isinstance(feature, EReference):
                if feature.containment:
                    self._load_containment(obj, feature, value)
                else:
                    self._load_cross_reference(obj, feature, value)
            else:
                assert isinstance(feature, EAttribute)
                self._load_attribute(obj, feature, value)

        return obj

    def _resolve_eclass(
        self, data: dict[str, Any], expected_type: EClass | None
    ) -> EClass | None:
        eclass_uri = data.get("eClass")
        if eclass_uri:
            return self._resolve_type(eclass_uri)
        return expected_type

    def _resolve_type(self, eclass_uri: str) -> EClass | None:
        hash_index = eclass_uri.find("#")
        if hash_index < 0:
            self._error(f"Invalid eClass URI (no '#'): {eclass_uri}")
            return None
        ns_uri = eclass_uri[:hash_index]
        fragment = eclass_uri[hash_index + 1 :].lstrip("/")
        pkg = self._package_registry.get_e_package(ns_uri)
        if pkg is None:
            self._error(f"Package not found for nsURI: {ns_uri}")
            return None
        classifier = pkg.get_e_classifier(fragment)
        if classifier is None:
            self._error(f"Classifier '{fragment}' not found in package '{ns_uri}'")
            return None
        if not isinstance(classifier, EClass):
            self._error(f"'{fragment}' is not an EClass")
            return None
        return classifier

    def _load_attribute(self, obj: EObject, attr: EAttribute, value: Any) -> None:
        if attr.many:
            items = value if isinstance(value, list) else [value]
            target = obj.e_get(attr)
            for item in items:
                target.add(self._convert_attribute_value(attr, item))
        else:
            obj.e_set(attr, self._convert_attribute_value(attr, value))

    def _convert_attribute_value(self, attr: EAttribute, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            e_type = attr.e_type
            if isinstance(e_type, EDataType) and e_type.e_package is not None:
                factory = e_type.e_package.e_factory_instance
                try:
                    return factory.create_from_string(e_type, value)
                except (ValueError, TypeError):
                    return value
        return value

    def _load_containment(self, obj: EObject, ref: EReference, value: Any) -> None:
        e_type = ref.e_type
        expected = e_type if isinstance(e_type, EClass) else None
        if ref.many:
            items = value if isinstance(value, list) else [value]
            target = obj.e_get(ref)
            for item in items:
                if isinstance(item, dict):
                    child = self._load_object(item, expected)
                    if child is not None:
                        target.add(child)
        elif isinstance(value, dict):
            child = self._load_object(value, expected)
            if child is not None:
                obj.e_set(ref, child)

    def _load_cross_reference(self, obj: EObject, ref: EReference, value: Any) -> None:
        items = value if isinstance(value, list) else [value]
        for item in items:
            if isinstance(item, dict) and "$ref" in item:
                self._forward_references.append(_ForwardReference(obj, ref, item["$ref"]))

    def _handle_forward_references(self) -> None:
        for fwd in self._forward_references:
            resolved = self._resolve_reference(fwd.value)
            if resolved is not None:
                self._set_reference_value(fwd.obj, fwd.feature, resolved)
            else:
                proxy = self._create_proxy(fwd.feature, fwd.value)  # type: ignore[arg-type]
                if proxy is not None:
                    self._set_reference_value(fwd.obj, fwd.feature, proxy)
                else:
                    self._error(f"Unresolved reference: {fwd.value}")
        self._forward_references = []

    def _set_reference_value(
        self, obj: EObject, feature: EStructuralFeature, value: EObject
    ) -> None:
        if feature.many:
            obj.e_get(feature).add(value)
        else:
            obj.e_set(feature, value)

    def _resolve_reference(self, ref: str) -> EObject | None:
        assert self._resource is not None
        hash_index = ref.find("#")
        if hash_index > 0:
            base_uri = ref[:hash_index]
            fragment = ref[hash_index + 1 :]
            current_uri = self._resource.get_uri()
            if current_uri is not None and str(current_uri) == base_uri:
                return self._resource.get_e_object(fragment)
            pkg = self._package_registry.get_e_package(base_uri)
            if pkg is not None:
                return self._resolve_fragment_in_package(pkg, fragment)
            rs = self._resource.get_resource_set()
            if rs is not None:
                external = rs.get_resource(URI.create_uri(base_uri), True)
                if external is not None:
                    return external.get_e_object(fragment)
            return None
        if ref.startswith("#"):
            return self._resource.get_e_object(ref[1:])
        return self._resource.get_e_object(ref)

    def _resolve_fragment_in_package(self, pkg: EPackage, fragment: str) -> EObject | None:
        path = fragment.lstrip("/")
        if not path:
            return pkg
        return resolve_name_path(pkg, path.split("/"))

    def _create_proxy(self, feature: EReference, uri_value: str) -> EObject | None:
        assert self._resource is not None
        hash_index = uri_value.find("#")
        resource_uri = self._resource.get_uri()
        if hash_index > 0:
            proxy_uri = URI.create_uri(uri_value)
        elif hash_index == 0:
            proxy_uri = URI.create_uri(
                (str(resource_uri) if resource_uri is not None else "") + uri_value
            )
        else:
            base = str(resource_uri) if resource_uri is not None else ""
            proxy_uri = URI.create_uri(f"{base}#{uri_value}")

        e_type = feature.e_type
        eclass = e_type if isinstance(e_type, EClass) else None
        proxy = EProxyImpl(proxy_uri, eclass)
        proxy.e_set_resource(self._resource)
        return proxy  # type: ignore[return-value]

    def _error(self, message: str) -> None:
        self._errors.append(message)

    def get_errors(self) -> list[str]:
        return self._errors
