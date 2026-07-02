"""EcoreUtil — utility methods for working with Ecore models.

Mirrors ``src/util/EcoreUtil.ts``: proxy resolution, copying, containment
queries, and instance checks.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from emf.collections.elist import EList
from emf.ecore.eobject import EObject
from emf.resource.uri import URI

if TYPE_CHECKING:
    from emf.ecore.classifier import EClass
    from emf.resource.resource import Resource
    from emf.resource.resource_set import ResourceSet


def _is_proxy(value: Any) -> bool:
    # EProxyImpl is intentionally not an EObject subclass, so proxy detection is
    # duck-typed rather than isinstance-based.
    checker = getattr(value, "e_is_proxy", None)
    return bool(callable(checker) and checker())


class EcoreUtil:
    """Static helpers for Ecore models (all methods are ``@staticmethod``)."""

    @staticmethod
    def resolve(proxy: EObject, context: EObject) -> EObject:
        if proxy is None or not _is_proxy(proxy):
            return proxy
        return cast("EObject", context.e_resolve_proxy(proxy))

    @staticmethod
    def resolve_with_resource(proxy: EObject, resource: Resource) -> EObject:
        if not proxy.e_is_proxy():
            return proxy
        rs = resource.get_resource_set()
        if rs is None:
            return proxy
        return EcoreUtil.resolve_with_resource_set(proxy, rs, resource.get_uri())

    @staticmethod
    def resolve_with_resource_set(
        proxy: EObject, resource_set: ResourceSet, base_uri: URI | None = None
    ) -> EObject:
        if not proxy.e_is_proxy():
            return proxy
        proxy_uri = proxy.e_proxy_uri()
        if proxy_uri is None:
            return proxy
        uri_str = str(proxy_uri)
        hash_index = uri_str.find("#")
        if hash_index > 0:
            resource_uri_str = uri_str[:hash_index]
            fragment = uri_str[hash_index + 1 :]
            if base_uri is not None and "://" not in resource_uri_str:
                resource_uri = URI.create_uri(resource_uri_str).resolve(base_uri)
            else:
                resource_uri = URI.create_uri(resource_uri_str)
            target = resource_set.get_resource(resource_uri, True)
            if target is not None:
                resolved = target.get_e_object(fragment)
                if resolved is not None:
                    return resolved
        elif hash_index == 0:
            fragment = uri_str[1:]
            for resource in resource_set.get_resources():
                resolved = resource.get_e_object(fragment)
                if resolved is not None:
                    return resolved
        return proxy

    @staticmethod
    def resolve_all(resource: Resource) -> None:
        for root in list(resource.get_contents()):
            EcoreUtil.resolve_all_in_object(root)

    @staticmethod
    def resolve_all_in_resource_set(resource_set: ResourceSet) -> None:
        for resource in resource_set.get_resources():
            EcoreUtil.resolve_all(resource)

    @staticmethod
    def resolve_all_in_object(obj: EObject) -> None:
        eclass = obj.e_class()
        if eclass is None:
            return
        for feature in eclass.e_all_references():
            value = obj.e_get(feature)
            if value is None:
                continue
            if isinstance(value, EList | list):
                for i in range(len(value)):
                    item = value[i]
                    if _is_proxy(item):
                        resolved = EcoreUtil.resolve(item, obj)
                        if resolved is not item:
                            value[i] = resolved
            elif _is_proxy(value):
                resolved = EcoreUtil.resolve(value, obj)
                if resolved is not value:
                    obj.e_set(feature, resolved)
        for content in obj.e_contents():
            EcoreUtil.resolve_all_in_object(content)

    @staticmethod
    def create(eclass: EClass) -> EObject:
        pkg = eclass.e_package
        if pkg is not None:
            return pkg.e_factory_instance.create(eclass)
        raise RuntimeError(f"Cannot create instance of {eclass.name} - no factory available")

    @staticmethod
    def get_uri(obj: EObject) -> URI | None:
        resource = obj.e_resource()
        if resource is None:
            return None
        resource_uri = resource.get_uri()
        fragment = resource.get_uri_fragment(obj)
        if resource_uri is not None and fragment:
            return URI.create_uri(f"{resource_uri}#{fragment}")
        return cast("URI | None", resource_uri)

    @staticmethod
    def get_root_container(obj: EObject) -> EObject:
        current = obj
        container = current.e_container()
        while container is not None:
            current = container
            container = current.e_container()
        return current

    @staticmethod
    def is_ancestor(ancestor: EObject, obj: EObject) -> bool:
        current = obj.e_container()
        while current is not None:
            if current is ancestor:
                return True
            current = current.e_container()
        return False

    @staticmethod
    def copy(obj: EObject) -> EObject:
        eclass = obj.e_class()
        assert eclass is not None
        copy = EcoreUtil.create(eclass)
        for attr in eclass.e_all_attributes():
            if not attr.derived and not attr.transient:
                value = obj.e_get(attr)
                if value is not None:
                    copy.e_set(attr, value)
        return copy

    @staticmethod
    def get_all_contents(resource: Resource, type_: EClass) -> list[EObject]:
        result: list[EObject] = []
        for root in resource.get_contents():
            if EcoreUtil.is_instance(root, type_):
                result.append(root)
            for descendant in root.e_all_contents():
                if EcoreUtil.is_instance(descendant, type_):
                    result.append(descendant)
        return result

    @staticmethod
    def is_instance(obj: EObject, type_: EClass) -> bool:
        object_class = obj.e_class()
        if object_class is None:
            return False
        return object_class is type_ or EcoreUtil.is_super_type_of(type_, object_class)

    @staticmethod
    def is_super_type_of(super_type: EClass, sub_type: EClass) -> bool:
        for st in sub_type.e_super_types:
            if st is super_type or EcoreUtil.is_super_type_of(super_type, st):
                return True
        return False
