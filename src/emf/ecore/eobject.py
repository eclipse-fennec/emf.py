"""EObject — root of all modeled objects, with the reflective runtime built in.

Merges the ``EObject``/``InternalEObject`` interfaces with ``BasicEObject``/
``DynamicEObject`` from the references into one concrete, instantiable base
(an idiomatic Python adaptation; behavior follows EMF). Feature values are held
in a dict keyed by feature name; many-valued features lazily materialize an
:class:`~emf.collections.elist.EList` that maintains containment links.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING, Any

from emf.collections.elist import EList, EObjectContainmentEList, EObjectEList
from emf.notify.adapter import Adapter, is_adapter_internal
from emf.notify.notification import Notification, NotificationType
from emf.notify.notifier import Notifier

if TYPE_CHECKING:
    from emf.ecore.classifier import EClass
    from emf.ecore.feature import EReference, EStructuralFeature


class EObject(Notifier):
    """The root interface/implementation for all modeled objects.

    All EMF methods are prefixed with ``e_`` to keep them clear of client code.
    As a :class:`~emf.notify.notifier.Notifier`, every EObject can host adapters.
    """

    def __init__(self, eclass: EClass | None = None) -> None:
        self._eclass = eclass
        self._e_settings: dict[str, Any] = {}
        self._e_resource: Any = None
        self._e_container: EObject | None = None
        self._e_container_feature: EReference | None = None
        self._e_proxy_uri: Any = None
        self._e_adapters: list[Adapter] = []
        self._e_deliver: bool = True

    # ----- reflection ------------------------------------------------------

    def e_class(self) -> EClass | None:
        """The meta class describing this object's reflective features."""
        return self._eclass

    def e_get(self, feature: EStructuralFeature, resolve: bool = True) -> Any:
        """Return the value of ``feature``; many-valued features yield an EList."""
        name = feature.name or ""
        if name in self._e_settings:
            value = self._e_settings[name]
            # Resolve a single-valued reference proxy on access (mirrors EObjectEList
            # for the many-valued case). EProxyImpl is duck-typed, not an EObject.
            if resolve and not feature.many and _is_proxy(value):
                resolved = self.e_resolve_proxy(value)
                if resolved is not value:
                    self._e_settings[name] = resolved
                    return resolved
            return value

        if feature.many:
            value = self._create_list(feature)
            self._e_settings[name] = value
            return value

        # A container reference (opposite of a containment) is derived from the
        # container link rather than stored, mirroring EMF's eContainer-backed eGet.
        if _is_container_ref(feature):
            container = self._e_container
            opposite = getattr(feature, "e_opposite", None)
            if container is not None and self._e_container_feature is opposite:
                return container
            return None

        return feature.default_value

    def e_set(self, feature: EStructuralFeature, new_value: Any) -> None:
        """Set ``feature``. For many-valued features, replaces the list contents."""
        if feature.many:
            current = self.e_get(feature)
            assert isinstance(current, EList)
            current.clear()
            if new_value:
                current.add_all(new_value)
            return

        name = feature.name or ""
        old_value = self._e_settings.get(name)
        if old_value is new_value:
            return
        self._e_settings[name] = new_value

        if _is_containment(feature):
            if isinstance(old_value, EObject):
                old_value.e_set_container(None, None)
            if isinstance(new_value, EObject):
                new_value.e_set_container(self, feature)  # type: ignore[arg-type]
        else:
            opposite = _opposite_ref(feature)
            if opposite is not None:
                if isinstance(old_value, EObject):
                    old_value._e_inverse_unset_or_remove(self, opposite)
                if isinstance(new_value, EObject):
                    new_value._e_inverse_set_or_add(self, opposite)

        self._notify(NotificationType.SET, feature, old_value, new_value)

    def e_is_set(self, feature: EStructuralFeature) -> bool:
        name = feature.name or ""
        if feature.many:
            value = self._e_settings.get(name)
            return value is not None and len(value) > 0
        return name in self._e_settings and self._e_settings[name] != feature.default_value

    def e_unset(self, feature: EStructuralFeature) -> None:
        name = feature.name or ""
        old_value = self._e_settings.get(name)

        if feature.many and isinstance(old_value, EList):
            old_value.clear()
            return

        self._e_settings.pop(name, None)

        if _is_containment(feature) and isinstance(old_value, EObject):
            old_value.e_set_container(None, None)
        else:
            opposite = _opposite_ref(feature)
            if opposite is not None and isinstance(old_value, EObject):
                old_value._e_inverse_unset_or_remove(self, opposite)

        self._notify(NotificationType.UNSET, feature, old_value, feature.default_value)

    def e_invoke(self, operation: Any, arguments: list[Any]) -> Any:
        raise NotImplementedError(f"Operation {operation.name} not implemented")

    # ----- inverse (opposite) maintenance ---------------------------------

    def _e_basic_set_ref(self, feature: EStructuralFeature, value: Any) -> None:
        """Set a single-valued reference without triggering inverse/containment."""
        name = feature.name or ""
        old = self._e_settings.get(name)
        if old is value:
            return
        self._e_settings[name] = value
        self._notify(NotificationType.SET, feature, old, value)

    def _e_inverse_set_or_add(self, other: EObject, opp: EReference) -> None:
        """Put ``other`` into this object's ``opp`` feature (no further inversion)."""
        if opp.many:
            target = self.e_get(opp)
            if isinstance(target, EList) and other not in target._data:
                target._basic_add(other)
        else:
            old = self._e_settings.get(opp.name or "")
            if old is other:
                return
            if isinstance(old, EObject) and opp.e_opposite is not None:
                old._e_inverse_unset_or_remove(self, opp.e_opposite)
            self._e_basic_set_ref(opp, other)

    def _e_inverse_unset_or_remove(self, other: EObject, opp: EReference) -> None:
        """Remove ``other`` from this object's ``opp`` feature (no further inversion)."""
        if opp.many:
            target = self.e_get(opp)
            if isinstance(target, EList) and other in target._data:
                target._basic_remove(other)
        elif self._e_settings.get(opp.name or "") is other:
            self._e_basic_set_ref(opp, None)

    def _create_list(self, feature: EStructuralFeature) -> EList[Any]:
        from emf.ecore.feature import EReference

        if isinstance(feature, EReference):
            if feature.containment:
                return EObjectContainmentEList(self, feature)
            return EObjectEList(self, feature)
        return EList(self, feature)

    # ----- containment & navigation ---------------------------------------

    def e_resource(self) -> Any:
        return self._e_container.e_resource() if self._e_container else self._e_resource

    def e_set_resource(self, resource: Any) -> None:
        self._e_resource = resource

    def e_container(self) -> EObject | None:
        return self._e_container

    def e_set_container(
        self, container: EObject | None, feature: EReference | None
    ) -> None:
        self._e_container = container
        self._e_container_feature = feature

    def e_containing_feature(self) -> EStructuralFeature | None:
        return self._e_container_feature

    def e_containment_feature(self) -> EReference | None:
        return self._e_container_feature

    def e_contents(self) -> list[EObject]:
        contents: list[EObject] = []
        eclass = self.e_class()
        if eclass is None:
            return contents
        for feature in eclass.e_all_containments():
            value = self.e_get(feature)
            if value is None:
                continue
            if isinstance(value, EList | list):
                contents.extend(value)
            else:
                contents.append(value)
        return contents

    def e_all_contents(self) -> Iterator[EObject]:
        for child in self.e_contents():
            yield child
            yield from child.e_all_contents()

    def e_cross_references(self) -> list[EObject]:
        refs: list[EObject] = []
        eclass = self.e_class()
        if eclass is None:
            return refs
        for ref in eclass.e_all_references():
            if ref.containment:
                continue
            value = self.e_get(ref)
            if value is None:
                continue
            if isinstance(value, EList | list):
                refs.extend(value)
            else:
                refs.append(value)
        return refs

    # ----- proxy -----------------------------------------------------------

    def e_is_proxy(self) -> bool:
        return self._e_proxy_uri is not None

    def e_proxy_uri(self) -> Any:
        return self._e_proxy_uri

    def e_set_proxy_uri(self, uri: Any) -> None:
        self._e_proxy_uri = uri

    def e_resolve_proxy(self, proxy: Any) -> Any:
        """Resolve ``proxy`` against this object's resource set, or return it as-is."""
        from emf.resource.uri import URI

        proxy_uri = proxy.e_proxy_uri()
        if proxy_uri is None:
            return proxy
        resource = self.e_resource()
        if resource is None:
            return proxy
        resource_set = resource.get_resource_set()
        if resource_set is None:
            return proxy

        uri_str = str(proxy_uri)
        hash_index = uri_str.find("#")
        if hash_index > 0:
            resource_uri_str = uri_str[:hash_index]
            fragment = uri_str[hash_index + 1 :]
            current_uri = resource.get_uri()
            if current_uri is not None and "://" not in resource_uri_str:
                resource_uri = URI.create_uri(resource_uri_str).resolve(current_uri)
            else:
                resource_uri = URI.create_uri(resource_uri_str)
            target = resource_set.get_resource(resource_uri, True)
            if target is not None:
                resolved = target.get_e_object(fragment)
                if resolved is not None:
                    return resolved
        else:
            fragment = uri_str[1:] if hash_index == 0 else uri_str
            resolved = resource.get_e_object(fragment)
            if resolved is not None:
                return resolved
        return proxy

    def e_internal_container(self) -> EObject | None:
        return self._e_container

    # ----- notification ----------------------------------------------------

    def e_adapters(self) -> list[Adapter]:
        return self._e_adapters

    def e_deliver(self) -> bool:
        return self._e_deliver

    def e_set_deliver(self, deliver: bool) -> None:
        self._e_deliver = deliver

    def e_notify(self, notification: Notification) -> None:
        if self._e_deliver and self._e_adapters:
            for adapter in list(self._e_adapters):
                adapter.notify_changed(notification)

    def e_adapter_add(self, adapter: Adapter) -> None:
        """Attach ``adapter`` and set this object as its target."""
        self._e_adapters.append(adapter)
        adapter.set_target(self)

    def e_adapter_remove(self, adapter: Adapter) -> bool:
        """Detach ``adapter``, firing a REMOVING_ADAPTER notification first."""
        if adapter not in self._e_adapters:
            return False
        if self._e_deliver:
            adapter.notify_changed(
                Notification(self, NotificationType.REMOVING_ADAPTER, None, adapter, None)
            )
        self._e_adapters.remove(adapter)
        if is_adapter_internal(adapter):
            adapter.unset_target(self)  # type: ignore[attr-defined]
        else:
            adapter.set_target(None)
        return True

    def _notify(
        self,
        event_type: NotificationType,
        feature: EStructuralFeature,
        old_value: Any,
        new_value: Any,
    ) -> None:
        if self._e_deliver and self._e_adapters:
            self.e_notify(Notification(self, event_type, feature, old_value, new_value))

    def __repr__(self) -> str:
        eclass = self.e_class()
        name = eclass.name if eclass is not None else type(self).__name__
        return f"<{name}@{id(self):x}>"


class DynamicEObject(EObject):
    """A model object whose meta class is supplied at construction time.

    Equivalent to ``DynamicEObject`` in the references / ``DynamicEObjectImpl``
    in Java EMF — the vehicle for Dynamic EMF (no generated code).
    """

    def __init__(self, eclass: EClass) -> None:
        super().__init__(eclass)


def _is_containment(feature: EStructuralFeature) -> bool:
    return bool(getattr(feature, "containment", False))


def _is_container_ref(feature: EStructuralFeature) -> bool:
    """True for a non-containment reference whose opposite is a containment.

    EMF treats such a reference as *derived*: its value is the object's container,
    not a stored setting (see ``EObject.eGet`` / ``eContainer`` in EMF).
    """
    from emf.ecore.feature import EReference

    return isinstance(feature, EReference) and feature.container


def _is_proxy(value: Any) -> bool:
    # EProxyImpl is intentionally not an EObject subclass, so detect proxies by
    # duck-typing rather than isinstance.
    checker = getattr(value, "e_is_proxy", None)
    return bool(callable(checker) and checker())


def _opposite_ref(feature: EStructuralFeature) -> EReference | None:
    """The opposite reference to maintain on change, or None.

    Only non-containment references with a non-containment opposite participate;
    containment/container links are tracked via ``e_container`` instead.
    """
    from emf.ecore.feature import EReference

    if isinstance(feature, EReference) and not feature.containment:
        opposite = feature.e_opposite
        if opposite is not None and not opposite.containment:
            return opposite
    return None


# --- Reflective metamodel bridge ---------------------------------------------

#: Maps a Python metamodel type to its Ecore meta class literal (filled by the
#: Ecore bootstrap). Lets metamodel objects report ``e_class()`` and reflect
#: their features onto the hand-written Python attributes.
_metaclass_registry: dict[type, EClass] = {}


def register_metaclass(py_type: type, eclass: EClass) -> None:
    _metaclass_registry[py_type] = eclass


class ReflectiveEObject(EObject):
    """Base for the metamodel classes: maps EMF features onto Python attributes.

    Each class contributes ``_OWN_E_FEATURES`` (EMF feature name → Python
    attribute name); the merged map across the MRO drives ``e_get``/``e_set``.
    ``e_class()`` resolves through :data:`_metaclass_registry`.
    """

    _OWN_E_FEATURES: dict[str, str] = {}

    @classmethod
    def _feature_attr_map(cls) -> dict[str, str]:
        cached = cls.__dict__.get("_E_FEATURE_MAP_CACHE")
        if cached is not None:
            return cached  # type: ignore[no-any-return]
        merged: dict[str, str] = {}
        for klass in reversed(cls.__mro__):
            merged.update(getattr(klass, "_OWN_E_FEATURES", {}))
        cls._E_FEATURE_MAP_CACHE = merged  # type: ignore[attr-defined]
        return merged

    def e_class(self) -> EClass | None:
        if self._eclass is not None:
            return self._eclass
        for klass in type(self).__mro__:
            eclass = _metaclass_registry.get(klass)
            if eclass is not None:
                return eclass
        return None

    def e_get(self, feature: EStructuralFeature, resolve: bool = True) -> Any:
        attr = self._feature_attr_map().get(feature.name or "")
        if attr is not None:
            return getattr(self, attr)
        return super().e_get(feature, resolve)

    def e_set(self, feature: EStructuralFeature, new_value: Any) -> None:
        attr = self._feature_attr_map().get(feature.name or "")
        if attr is None:
            super().e_set(feature, new_value)
            return
        if feature.many:
            target = getattr(self, attr)
            if hasattr(target, "clear"):
                target.clear()
            adder = getattr(target, "add", None) or getattr(target, "append", None)
            if adder is not None and new_value:
                for item in new_value:
                    adder(item)
        else:
            setattr(self, attr, new_value)

    def e_is_set(self, feature: EStructuralFeature) -> bool:
        attr = self._feature_attr_map().get(feature.name or "")
        if attr is None:
            return super().e_is_set(feature)
        value = getattr(self, attr)
        if feature.many:
            return value is not None and len(value) > 0
        return value is not None and value != feature.default_value

    def e_unset(self, feature: EStructuralFeature) -> None:
        attr = self._feature_attr_map().get(feature.name or "")
        if attr is None:
            super().e_unset(feature)
            return
        if feature.many:
            target = getattr(self, attr)
            if hasattr(target, "clear"):
                target.clear()
        else:
            setattr(self, attr, feature.default_value)
