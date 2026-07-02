"""EContentAdapter — an adapter that follows the containment hierarchy.

Mirrors ``src/notify/EContentAdapter.ts``. Installed on an EObject (or, later, a
Resource/ResourceSet), it attaches itself to every contained object and keeps in
sync as containment changes. Subclasses override :meth:`notify_changed` and must
call ``super().notify_changed(...)`` to preserve the containment tracking.
"""

from __future__ import annotations

from typing import Any

from emf.notify.adapter import AdapterInternal
from emf.notify.notification import Notification, NotificationType
from emf.notify.notifier import Notifier

# Note: EObject/EReference are duck-typed at runtime (``_is_eobject`` /
# ``_is_containment_reference``) so this module does not import ``emf.ecore``,
# which would create an import cycle (ecore.eobject -> emf.notify -> here).


class EContentAdapter(AdapterInternal):
    """Maintains itself as an adapter for all contained objects."""

    def __init__(self) -> None:
        super().__init__()
        self._iterating = False

    # ----- configuration ---------------------------------------------------

    def use_recursion(self) -> bool:
        return True

    def resolve(self) -> bool:
        return True

    # ----- notification handling -------------------------------------------

    def notify_changed(self, notification: Notification) -> None:
        self.self_adapt(notification)

    def self_adapt(self, notification: Notification) -> None:
        notifier = notification.get_notifier()
        feature = notification.get_feature()
        if _is_resource_set(notifier):
            if feature is not None and _feature_name(feature) == "resources":
                self.handle_containment(notification)
        elif _is_resource(notifier):
            if feature is not None and _feature_name(feature) == "contents":
                self.handle_containment(notification)
        elif _is_eobject(notifier):
            if _is_containment_reference(feature):
                self.handle_containment(notification)

    def handle_containment(self, notification: Notification) -> None:
        event = notification.get_event_type()
        old_value = notification.get_old_value()
        new_value = notification.get_new_value()

        if event == NotificationType.RESOLVE:
            if old_value is not None and self.has_adapter(old_value):
                self.remove_adapter(old_value)
                if new_value is not None:
                    self.add_adapter(new_value)
        elif event == NotificationType.UNSET:
            if old_value not in (True, False):
                if old_value is not None:
                    self.remove_adapter_with_checks(old_value, False, True)
                if new_value is not None:
                    self.add_adapter(new_value)
        elif event == NotificationType.SET:
            if old_value is not None:
                self.remove_adapter_with_checks(old_value, False, True)
            if new_value is not None:
                self.add_adapter(new_value)
        elif event == NotificationType.ADD:
            if new_value is not None:
                self.add_adapter(new_value)
        elif event == NotificationType.ADD_MANY:
            for value in new_value or []:
                self.add_adapter(value)
        elif event == NotificationType.REMOVE:
            if old_value is not None:
                check_container = _is_resource(notification.get_notifier())
                check_resource = notification.get_feature() is not None
                self.remove_adapter_with_checks(old_value, check_container, check_resource)
        elif event == NotificationType.REMOVE_MANY:
            check_container = _is_resource(notification.get_notifier())
            check_resource = notification.get_feature() is not None
            for value in old_value or []:
                self.remove_adapter_with_checks(value, check_container, check_resource)

    # ----- (un)installation -------------------------------------------------

    def set_target(self, target: Notifier | None) -> None:
        if target is None:
            self._target = None
        elif _is_eobject(target):
            self.set_target_eobject(target)
        elif _is_resource(target) or _is_resource_set(target):
            self.basic_set_target(target)
            for child in _children_of(target):
                self.add_adapter(child)
        else:
            self.basic_set_target(target)

    def basic_set_target(self, target: Notifier | None) -> None:
        self._target = target

    def set_target_eobject(self, target: Any) -> None:
        self.basic_set_target(target)
        if self.use_recursion():
            for child in target.e_contents():
                self.add_adapter(child)
        elif not self._iterating:
            self._iterating = True
            self.add_adapter_to_all_contents(target)
            self._iterating = False

    def unset_target(self, target: Notifier) -> None:
        if _is_eobject(target):
            self.unset_target_eobject(target)
        elif _is_resource(target) or _is_resource_set(target):
            self.basic_unset_target(target)
            for child in _children_of(target):
                self.remove_adapter_with_checks(child, False, False)
        else:
            self.basic_unset_target(target)

    def basic_unset_target(self, target: Notifier) -> None:
        if self._target is target:
            self._target = None

    def unset_target_eobject(self, target: Any) -> None:
        self.basic_unset_target(target)
        if self.use_recursion():
            for child in target.e_contents():
                self.remove_adapter_with_checks(child, False, True)
        elif not self._iterating:
            self._iterating = True
            self.remove_adapter_from_all_contents(target)
            self._iterating = False

    # ----- adapter list maintenance ----------------------------------------

    def add_adapter(self, notifier: Notifier) -> None:
        adapters = notifier.e_adapters()
        if self not in adapters:
            adapters.append(self)
            if _is_eobject(notifier):
                self.set_target_eobject(notifier)

    def remove_adapter_with_checks(
        self, notifier: Notifier, check_container: bool, check_resource: bool
    ) -> None:
        if (check_container or check_resource) and _is_eobject(notifier):
            eobj: Any = notifier
            if check_resource:
                resource = eobj.e_resource()
                if resource is not None and self.has_adapter(resource):
                    return
            if check_container:
                container = eobj.e_container()
                if container is not None and self.has_adapter(container):
                    return
        self.remove_adapter(notifier)

    def remove_adapter(self, notifier: Notifier) -> None:
        adapters = notifier.e_adapters()
        if self in adapters:
            adapters.remove(self)

    def has_adapter(self, notifier: Notifier) -> bool:
        return self in notifier.e_adapters()

    def add_adapter_to_all_contents(self, target: Any) -> None:
        stack: list[Any] = [target]
        while stack:
            current = stack.pop()
            for child in current.e_contents():
                if not self.has_adapter(child):
                    self.add_adapter(child)
                    stack.append(child)

    def remove_adapter_from_all_contents(self, target: Any) -> None:
        stack: list[Any] = [target]
        while stack:
            current = stack.pop()
            for child in current.e_contents():
                self.remove_adapter_with_checks(child, False, True)
                stack.append(child)


def _feature_name(feature: Any) -> str | None:
    return getattr(feature, "name", None)


def _is_eobject(obj: Any) -> bool:
    return hasattr(obj, "e_class") and hasattr(obj, "e_contents")


def _is_containment_reference(feature: Any) -> bool:
    # An EReference carries ``e_opposite``; containment refs report containment True.
    return hasattr(feature, "e_opposite") and bool(getattr(feature, "containment", False))


def _is_resource(obj: Any) -> bool:
    return hasattr(obj, "get_contents") and hasattr(obj, "get_uri")


def _is_resource_set(obj: Any) -> bool:
    return hasattr(obj, "get_resources") and hasattr(obj, "create_resource")


def _children_of(target: Any) -> list[Any]:
    if _is_resource_set(target):
        return list(target.get_resources())
    if _is_resource(target):
        return list(target.get_contents())
    return []
