"""Adapter — a receiver of notifications.

Mirrors ``src/notify/Adapter.ts``. ``Adapter`` is the contract (ABC),
``AdapterImpl`` the concrete base storing a target, and ``AdapterInternal`` adds
``unset_target`` so an adapter can react when detached (used by EContentAdapter).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from emf.notify.notification import Notification
    from emf.notify.notifier import Notifier


class Adapter(ABC):
    """Receives change notifications, optionally bound to a target notifier."""

    @abstractmethod
    def notify_changed(self, notification: Notification) -> None: ...

    @abstractmethod
    def get_target(self) -> Notifier | None: ...

    @abstractmethod
    def set_target(self, target: Notifier | None) -> None: ...

    @abstractmethod
    def is_adapter_for_type(self, type_: Any) -> bool: ...


class AdapterImpl(Adapter):
    """Base adapter that stores its target; ``notify_changed`` stays abstract."""

    def __init__(self) -> None:
        self._target: Notifier | None = None

    def get_target(self) -> Notifier | None:
        return self._target

    def set_target(self, target: Notifier | None) -> None:
        self._target = target

    def is_adapter_for_type(self, type_: Any) -> bool:
        return False


class AdapterInternal(AdapterImpl):
    """An adapter notified when it is removed from a notifier."""

    @abstractmethod
    def unset_target(self, old_target: Notifier) -> None: ...


def is_adapter_internal(adapter: Adapter) -> bool:
    """Return whether ``adapter`` reacts to being detached (has ``unset_target``)."""
    unset = getattr(adapter, "unset_target", None)
    return callable(unset)
