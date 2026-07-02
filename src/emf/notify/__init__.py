"""Notification framework: notifications, adapters, notifiers, content adapter."""

from emf.notify.adapter import (
    Adapter,
    AdapterImpl,
    AdapterInternal,
    is_adapter_internal,
)
from emf.notify.econtent_adapter import EContentAdapter
from emf.notify.notification import (
    NO_FEATURE_ID,
    NO_INDEX,
    Notification,
    NotificationType,
)
from emf.notify.notifier import BasicNotifier, Notifier

__all__ = [
    "Notification",
    "NotificationType",
    "NO_INDEX",
    "NO_FEATURE_ID",
    "Adapter",
    "AdapterImpl",
    "AdapterInternal",
    "is_adapter_internal",
    "Notifier",
    "BasicNotifier",
    "EContentAdapter",
]
