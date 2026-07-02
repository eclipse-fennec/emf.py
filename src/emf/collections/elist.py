"""EList — a list that manages containment/inverse links and fires notifications.

Mirrors ``src/EList.ts``. In Python the list is a ``collections.abc.MutableSequence``
subclass, so native ``lst[i]``, ``len(lst)``, ``del lst[i]``, ``x in lst``, iteration,
``append``/``extend``/``remove``/``pop`` all work and route through the same hooks as
the EMF-style methods (``add``, ``add_at``, ``set``, ``remove_at``, ``move`` …). The
TypeScript ``createIndexedProxy`` workaround is unnecessary and omitted.

Notification delivery is wired here but is a no-op until adapters exist (Phase 3).
"""

from __future__ import annotations

from collections.abc import Iterable, MutableSequence
from typing import TYPE_CHECKING, Any, TypeVar, cast

from emf.notify.notification import NO_INDEX, Notification, NotificationType

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.ecore.feature import EReference, EStructuralFeature

T = TypeVar("T")


class EList(MutableSequence[T]):
    """Notifying list, backed by a plain Python list.

    Equivalent to ``BasicEList``/``EObjectEList`` in the references.
    """

    def __init__(
        self,
        owner: EObject | None = None,
        feature: EStructuralFeature | None = None,
    ) -> None:
        self._data: list[T] = []
        self._owner = owner
        self._feature = feature

    # ----- owner / feature -------------------------------------------------

    def get_owner(self) -> EObject | None:
        return self._owner

    def get_feature(self) -> EStructuralFeature | None:
        """The feature this list realizes. Overridable for lazy resolution."""
        return self._feature

    # ----- MutableSequence protocol ---------------------------------------

    def __len__(self) -> int:
        return len(self._data)

    def __getitem__(self, index: Any) -> Any:
        return self._data[index]

    def __setitem__(self, index: Any, value: Any) -> None:
        if isinstance(index, slice):
            raise TypeError("slice assignment is not supported on EList")
        self.set(index, value)

    def __delitem__(self, index: Any) -> None:
        if isinstance(index, slice):
            for i in reversed(range(*index.indices(len(self._data)))):
                self.remove_at(i)
            return
        if index < 0:
            index += len(self._data)
        self.remove_at(index)

    def insert(self, index: int, value: T) -> None:
        """Insert ``value`` before ``index`` (drives ``append``/``add``/``add_at``)."""
        if index < 0:
            index += len(self._data)
        if index < 0 or index > len(self._data):
            raise IndexError(f"index {index} out of range for list of size {len(self._data)}")
        self._data.insert(index, value)
        self._did_add(index, value)

    # ----- EMF-style API ---------------------------------------------------

    def size(self) -> int:
        return len(self._data)

    def is_empty(self) -> bool:
        return not self._data

    def contains(self, element: T) -> bool:
        return element in self._data

    def index_of(self, element: T) -> int:
        try:
            return self._data.index(element)
        except ValueError:
            return -1

    def get(self, index: int) -> T:
        return self._data[index]

    def set(self, index: int, element: T) -> T:
        old = self._data[index]
        if old is element:
            return old
        self._data[index] = element
        self._did_set(index, element, old)
        return old

    def add(self, element: T) -> bool:
        self.insert(len(self._data), element)
        return True

    def add_at(self, index: int, element: T) -> None:
        self.insert(index, element)

    def add_all(self, elements: Iterable[T]) -> bool:
        items = list(elements)
        if not items:
            return False
        index = len(self._data)
        self._data.extend(items)
        self._did_add_many(index, items)
        return True

    def add_all_at(self, index: int, elements: Iterable[T]) -> bool:
        items = list(elements)
        if not items:
            return False
        if index < 0 or index > len(self._data):
            raise IndexError(f"index {index} out of range for list of size {len(self._data)}")
        self._data[index:index] = items
        self._did_add_many(index, items)
        return True

    def remove(self, element: T) -> bool:  # type: ignore[override]
        # EMF's remove returns whether the list changed (vs. MutableSequence's None).
        index = self.index_of(element)
        if index == -1:
            return False
        self.remove_at(index)
        return True

    def remove_at(self, index: int) -> T:
        removed = self._data.pop(index)
        self._did_remove(index, removed)
        return removed

    def clear(self) -> None:
        if not self._data:
            return
        old = list(self._data)
        self._data.clear()
        self._did_clear(old)

    def move(self, to_index: int, from_index: int) -> T:
        if not 0 <= from_index < len(self._data):
            raise IndexError(f"from_index {from_index} out of range")
        if not 0 <= to_index < len(self._data):
            raise IndexError(f"to_index {to_index} out of range")
        element = self._data[from_index]
        if from_index == to_index:
            return element
        del self._data[from_index]
        self._data.insert(to_index, element)
        self._did_move(to_index, element, from_index)
        return element

    def to_array(self) -> list[T]:
        return list(self._data)

    # ----- basic (no-inverse) mutation, used by opposite maintenance -------

    def _basic_add(self, element: T) -> None:
        self._data.append(element)
        self._did_add(len(self._data) - 1, element)

    def _basic_remove(self, element: T) -> None:
        if element in self._data:
            index = self._data.index(element)
            self._data.pop(index)
            self._did_remove(index, element)

    # ----- notification hooks ---------------------------------------------

    def _did_add(self, index: int, element: T) -> None:
        self._dispatch(NotificationType.ADD, None, element, index)

    def _did_add_many(self, index: int, elements: list[T]) -> None:
        self._dispatch(NotificationType.ADD_MANY, None, elements, index)

    def _did_remove(self, index: int, element: T) -> None:
        self._dispatch(NotificationType.REMOVE, element, None, index)

    def _did_clear(self, old_data: list[T]) -> None:
        if len(old_data) == 1:
            self._dispatch(NotificationType.REMOVE, old_data[0], None, 0)
        else:
            self._dispatch(NotificationType.REMOVE_MANY, old_data, None, NO_INDEX)

    def _did_set(self, index: int, new_element: T, old_element: T) -> None:
        self._dispatch(NotificationType.SET, old_element, new_element, index)

    def _did_move(self, to_index: int, element: T, from_index: int) -> None:
        # For MOVE the old value is the previous position.
        self._dispatch(NotificationType.MOVE, from_index, element, to_index)

    def _dispatch(
        self,
        event_type: NotificationType,
        old_value: Any,
        new_value: Any,
        position: int,
    ) -> None:
        owner = self._owner
        feature = self.get_feature()
        if owner is None or feature is None:
            return
        if not owner.e_deliver() or not owner.e_adapters():
            return
        owner.e_notify(
            Notification(owner, event_type, feature, old_value, new_value, position)
        )

    def __repr__(self) -> str:
        return f"EList({self._data!r})"


class EObjectContainmentEList(EList["EObject"]):
    """Containment list: maintains the child→container link on every mutation."""

    def __init__(self, owner: EObject, feature: EReference) -> None:
        super().__init__(owner, feature)

    # Remove incoming elements from any previous container first.
    def insert(self, index: int, value: EObject) -> None:
        self._remove_from_old_container(value)
        super().insert(index, value)

    def add_all(self, elements: Iterable[EObject]) -> bool:
        items = list(elements)
        for element in items:
            self._remove_from_old_container(element)
        return super().add_all(items)

    def add_all_at(self, index: int, elements: Iterable[EObject]) -> bool:
        items = list(elements)
        for element in items:
            self._remove_from_old_container(element)
        return super().add_all_at(index, items)

    def set(self, index: int, element: EObject) -> EObject:
        self._remove_from_old_container(element)
        return super().set(index, element)

    def _did_add(self, index: int, element: EObject) -> None:
        self._set_container(element)
        super()._did_add(index, element)

    def _did_add_many(self, index: int, elements: list[EObject]) -> None:
        for element in elements:
            self._set_container(element)
        super()._did_add_many(index, elements)

    def _did_remove(self, index: int, element: EObject) -> None:
        self._unset_container(element)
        super()._did_remove(index, element)

    def _did_clear(self, old_data: list[EObject]) -> None:
        for element in old_data:
            self._unset_container(element)
        super()._did_clear(old_data)

    def _did_set(self, index: int, new_element: EObject, old_element: EObject) -> None:
        self._unset_container(old_element)
        self._set_container(new_element)
        super()._did_set(index, new_element, old_element)

    def _set_container(self, element: EObject) -> None:
        feature = self.get_feature()
        if element is not None and self._owner is not None:
            element.e_set_container(self._owner, feature)  # type: ignore[arg-type]

    def _unset_container(self, element: EObject) -> None:
        if element is not None:
            element.e_set_container(None, None)

    def _remove_from_old_container(self, element: EObject) -> None:
        old_container = element.e_container()
        if old_container is not None and old_container is not self._owner:
            old_feature = element.e_containment_feature()
            if old_feature is not None and old_feature.many:
                old_list = old_container.e_get(old_feature)
                if isinstance(old_list, EList):
                    old_list.remove(element)


class EObjectEList(EList["EObject"]):
    """Non-containment reference list: proxy resolution + opposite maintenance."""

    def __init__(self, owner: EObject, feature: EReference) -> None:
        super().__init__(owner, feature)

    # ----- opposite (inverse) maintenance ---------------------------------

    def _opposite(self) -> EReference | None:
        from emf.ecore.feature import EReference

        feature = self._feature
        if isinstance(feature, EReference) and not feature.containment:
            opposite = feature.e_opposite
            if opposite is not None and not opposite.containment:
                return opposite
        return None

    def _inverse_add(self, element: EObject) -> None:
        from emf.ecore.eobject import EObject

        opposite = self._opposite()
        # Unresolved proxies (EProxyImpl) are not EObjects and carry no opposite.
        if opposite is not None and isinstance(element, EObject) and self._owner is not None:
            element._e_inverse_set_or_add(self._owner, opposite)

    def _inverse_remove(self, element: EObject) -> None:
        from emf.ecore.eobject import EObject

        opposite = self._opposite()
        if opposite is not None and isinstance(element, EObject) and self._owner is not None:
            element._e_inverse_unset_or_remove(self._owner, opposite)

    def insert(self, index: int, value: EObject) -> None:
        super().insert(index, value)
        self._inverse_add(value)

    def add_all(self, elements: Iterable[EObject]) -> bool:
        items = list(elements)
        changed = super().add_all(items)
        if changed:
            for element in items:
                self._inverse_add(element)
        return changed

    def add_all_at(self, index: int, elements: Iterable[EObject]) -> bool:
        items = list(elements)
        changed = super().add_all_at(index, items)
        if changed:
            for element in items:
                self._inverse_add(element)
        return changed

    def set(self, index: int, element: EObject) -> EObject:
        old = super().set(index, element)
        if old is not element:
            self._inverse_remove(old)
            self._inverse_add(element)
        return old

    def remove_at(self, index: int) -> EObject:
        removed = super().remove_at(index)
        self._inverse_remove(removed)
        return removed

    def clear(self) -> None:
        old_data = list(self._data)
        super().clear()
        for element in old_data:
            self._inverse_remove(element)

    def get(self, index: int) -> EObject:
        element = self._data[index]
        if element is not None and element.e_is_proxy() and self._owner is not None:
            resolved = self._owner.e_resolve_proxy(element)
            if resolved is not element:
                self._data[index] = resolved
                element = resolved
        return element

    def __getitem__(self, index: Any) -> Any:
        if isinstance(index, slice):
            return [self.get(i) for i in range(*index.indices(len(self._data)))]
        if index < 0:
            index += len(self._data)
        return self.get(index)

    def __iter__(self) -> Any:
        for i in range(len(self._data)):
            yield self.get(i)


class _ContentsFeature:
    """A synthetic feature standing in for a Resource's ``contents``.

    Lets resource-contents notifications carry a feature whose ``name`` is
    ``"contents"`` (recognized by :class:`~emf.notify.econtent_adapter.EContentAdapter`).
    """

    name = "contents"
    feature_id = -1
    default_value = None


_CONTENTS_FEATURE = _ContentsFeature()


class ResourceContentsEList(EList["EObject"]):
    """The root-object list of a Resource; maintains ``eResource`` links.

    Notifications are delivered to the owning resource (a Notifier) under the
    synthetic ``contents`` feature.
    """

    def __init__(self, resource: Any) -> None:
        super().__init__(None, None)
        self._resource = resource

    def get_feature(self) -> Any:
        return _CONTENTS_FEATURE

    def _did_add(self, index: int, element: EObject) -> None:
        self._set_resource(element)
        self._dispatch_to_resource(NotificationType.ADD, None, element, index)

    def _did_add_many(self, index: int, elements: list[EObject]) -> None:
        for element in elements:
            self._set_resource(element)
        self._dispatch_to_resource(NotificationType.ADD_MANY, None, elements, index)

    def _did_remove(self, index: int, element: EObject) -> None:
        self._unset_resource(element)
        self._dispatch_to_resource(NotificationType.REMOVE, element, None, index)

    def _did_clear(self, old_data: list[EObject]) -> None:
        for element in old_data:
            self._unset_resource(element)
        if len(old_data) == 1:
            self._dispatch_to_resource(NotificationType.REMOVE, old_data[0], None, 0)
        elif old_data:
            self._dispatch_to_resource(NotificationType.REMOVE_MANY, old_data, None, NO_INDEX)

    def _did_set(self, index: int, new_element: EObject, old_element: EObject) -> None:
        self._unset_resource(old_element)
        self._set_resource(new_element)
        self._dispatch_to_resource(NotificationType.SET, old_element, new_element, index)

    def _set_resource(self, element: EObject) -> None:
        if element is not None:
            element.e_set_resource(self._resource)

    def _unset_resource(self, element: EObject) -> None:
        if element is not None:
            element.e_set_resource(None)

    def _dispatch_to_resource(
        self, event_type: NotificationType, old_value: Any, new_value: Any, position: int
    ) -> None:
        resource = self._resource
        if resource is None or not resource.e_deliver() or not resource.e_adapters():
            return
        feature = cast("EStructuralFeature", _CONTENTS_FEATURE)
        resource.e_notify(
            Notification(resource, event_type, feature, old_value, new_value, position)
        )
