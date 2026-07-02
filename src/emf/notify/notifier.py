"""Notifier — a source of notification delivery.

Mirrors ``src/notify/Notifier.ts``. ``Notifier`` is the contract, ``BasicNotifier``
the standalone implementation. :class:`~emf.ecore.eobject.EObject` implements the
same protocol directly (it predates this module), so both can host adapters.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from emf.notify.adapter import Adapter, is_adapter_internal
from emf.notify.notification import Notification, NotificationType


class Notifier(ABC):
    """Hosts adapters and delivers notifications to them."""

    @abstractmethod
    def e_adapters(self) -> list[Adapter]: ...

    @abstractmethod
    def e_deliver(self) -> bool: ...

    @abstractmethod
    def e_set_deliver(self, deliver: bool) -> None: ...

    @abstractmethod
    def e_notify(self, notification: Notification) -> None: ...


class BasicNotifier(Notifier):
    """A concrete notifier managing an adapter list."""

    def __init__(self) -> None:
        self._e_adapters: list[Adapter] = []
        self._e_deliver: bool = True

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
        self._e_adapters.append(adapter)
        adapter.set_target(self)

    def e_adapter_remove(self, adapter: Adapter) -> bool:
        return remove_adapter(self, self._e_adapters, adapter, self._e_deliver)


def remove_adapter(
    notifier: object, adapters: list[Adapter], adapter: Adapter, deliver: bool
) -> bool:
    """Shared adapter-removal: fire REMOVING_ADAPTER, detach, notify target unset."""
    if adapter not in adapters:
        return False
    if deliver:
        adapter.notify_changed(
            Notification(notifier, NotificationType.REMOVING_ADAPTER, None, adapter, None)
        )
    adapters.remove(adapter)
    if is_adapter_internal(adapter):
        adapter.unset_target(notifier)  # type: ignore[attr-defined]
    else:
        adapter.set_target(None)
    return True
