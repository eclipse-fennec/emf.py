"""Notification core — event types and the Notification value object.

Mirrors ``src/notify/Notification.ts``. The full adapter/notifier framework
(``Adapter``, ``Notifier``, ``EContentAdapter``) lands in Phase 3; this module
provides the pieces that ``EList`` and the reflective API already need.
"""

from __future__ import annotations

import enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from emf.ecore.feature import EStructuralFeature

#: Sentinel for "no position information applicable".
NO_INDEX = -1
#: Sentinel for "no feature id applicable".
NO_FEATURE_ID = -1


class NotificationType(enum.IntEnum):
    """Event-type constants. Values match Java/TS EMF exactly."""

    SET = 1
    UNSET = 2
    ADD = 3
    REMOVE = 4
    ADD_MANY = 5
    REMOVE_MANY = 6
    MOVE = 7
    REMOVING_ADAPTER = 8
    RESOLVE = 9


class Notification:
    """A description of a feature change that occurred for some notifier.

    Mirrors ``NotificationImpl`` in the TS reference (the interface and the
    implementation are merged into one concrete class, an idiomatic adaptation).
    For a list change ``old_value``/``new_value`` carry the removed/added value(s);
    for a ``MOVE`` ``old_value`` is the old position.
    """

    def __init__(
        self,
        notifier: Any,
        event_type: NotificationType,
        feature: EStructuralFeature | None,
        old_value: Any,
        new_value: Any,
        position: int = NO_INDEX,
        was_set: bool = True,
    ) -> None:
        self._notifier = notifier
        self._event_type = event_type
        self._feature = feature
        self._old_value = old_value
        self._new_value = new_value
        self._position = position
        self._was_set = was_set

    def get_notifier(self) -> Any:
        return self._notifier

    def get_event_type(self) -> NotificationType:
        return self._event_type

    def get_feature(self) -> EStructuralFeature | None:
        return self._feature

    def get_feature_id(self) -> int:
        feature = self._feature
        if feature is None:
            return NO_FEATURE_ID
        fid = feature.feature_id
        return fid if fid is not None else NO_FEATURE_ID

    def get_old_value(self) -> Any:
        return self._old_value

    def get_new_value(self) -> Any:
        return self._new_value

    def get_position(self) -> int:
        return self._position

    def was_set(self) -> bool:
        return self._was_set

    def is_touch(self) -> bool:
        et = self._event_type
        if et in (NotificationType.RESOLVE, NotificationType.REMOVING_ADAPTER):
            return True
        if et in (
            NotificationType.ADD,
            NotificationType.ADD_MANY,
            NotificationType.REMOVE,
            NotificationType.REMOVE_MANY,
            NotificationType.MOVE,
        ):
            return False
        # SET / UNSET: a touch when nothing actually changed.
        return bool(self._old_value == self._new_value)

    def is_reset(self) -> bool:
        if self._feature is not None:
            return bool(self._new_value == self._feature.default_value)
        return False

    def merge(self, notification: Notification) -> bool:
        """Default implementation never merges."""
        return False

    def __repr__(self) -> str:
        feature_name = self._feature.name if self._feature is not None else "unknown"
        return (
            f"Notification({self._event_type.name}, feature={feature_name}, "
            f"old={self._old_value!r}, new={self._new_value!r})"
        )
