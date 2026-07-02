"""EProxyImpl — a lightweight stand-in for an unresolved cross-document reference.

Mirrors ``src/runtime/EProxyImpl.ts``. Holds the proxy URI and resolves it lazily
through the containing resource's resource set.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from emf.ecore.classifier import EClass
    from emf.ecore.eobject import EObject
    from emf.ecore.feature import EReference, EStructuralFeature
    from emf.resource.resource import Resource
    from emf.resource.uri import URI


class EProxyImpl:
    """A proxy object storing the URI of the real object it stands for."""

    def __init__(self, proxy_uri: URI, eclass: EClass | None = None) -> None:
        self._proxy_uri: URI | None = proxy_uri
        self._eclass = eclass
        self._resource: Resource | None = None

    # ----- proxy -----------------------------------------------------------

    def e_proxy_uri(self) -> URI | None:
        return self._proxy_uri

    def e_set_proxy_uri(self, uri: URI | None) -> None:
        self._proxy_uri = uri

    def e_is_proxy(self) -> bool:
        return self._proxy_uri is not None

    def e_resolve_proxy(self, proxy: EProxyImpl) -> Any:
        from emf.resource.uri import URI

        resource = self._resource
        if resource is not None:
            resource_set = resource.get_resource_set()
            proxy_uri = proxy.e_proxy_uri()
            if resource_set is not None and proxy_uri is not None:
                uri_str = str(proxy_uri)
                hash_index = uri_str.find("#")
                if hash_index > 0:
                    resource_uri = URI.create_uri(uri_str[:hash_index])
                    fragment = uri_str[hash_index + 1 :]
                    target = resource_set.get_resource(resource_uri, True)
                    if target is not None:
                        resolved = target.get_e_object(fragment)
                        if resolved is not None:
                            return resolved
                elif hash_index == 0:
                    resolved = resource.get_e_object(uri_str[1:])
                    if resolved is not None:
                        return resolved
        return proxy

    # ----- minimal EObject surface -----------------------------------------

    def e_internal_resource(self) -> Resource | None:
        return self._resource

    def e_set_resource(self, resource: Resource | None) -> None:
        self._resource = resource

    def e_internal_container(self) -> EObject | None:
        return None

    def e_class(self) -> EClass:
        if self._eclass is not None:
            return self._eclass
        raise RuntimeError("Proxy has no EClass - must be resolved first")

    def e_resource(self) -> Resource | None:
        return self._resource

    def e_container(self) -> EObject | None:
        return None

    def e_containing_feature(self) -> EStructuralFeature | None:
        return None

    def e_containment_feature(self) -> EReference | None:
        return None

    def e_contents(self) -> list[EObject]:
        return []

    def e_all_contents(self) -> Iterator[EObject]:
        return iter(())

    def e_cross_references(self) -> list[EObject]:
        return []

    def e_get(self, feature: EStructuralFeature, resolve: bool = True) -> Any:
        raise RuntimeError(f"Cannot get '{feature.name}' on unresolved proxy: {self._proxy_uri}")

    def e_set(self, feature: EStructuralFeature, new_value: Any) -> None:
        raise RuntimeError(f"Cannot set '{feature.name}' on unresolved proxy: {self._proxy_uri}")

    def e_is_set(self, feature: EStructuralFeature) -> bool:
        return False

    def e_unset(self, feature: EStructuralFeature) -> None:
        raise RuntimeError(f"Cannot unset '{feature.name}' on unresolved proxy: {self._proxy_uri}")

    def __repr__(self) -> str:
        return f"EProxy({self._proxy_uri})"
