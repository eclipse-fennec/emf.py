"""Port of ``tests/Notification.test.ts`` — Notification, Adapter, Notifier, EContentAdapter.

Note: EMFPy's containment ``EList`` fires notifications automatically, so the
EContentAdapter attaches to newly added children without any manual ``e_notify``
(the TS test fires it by hand). The ported tests assert the automatic behavior.
"""

from __future__ import annotations

import pytest

from emf import (
    AdapterImpl,
    BasicNotifier,
    EAttribute,
    EClass,
    EContentAdapter,
    EcoreDataTypes,
    EFactory,
    EPackage,
    EReference,
    Notification,
    NotificationType,
)


class RecordingAdapter(AdapterImpl):
    def __init__(self) -> None:
        super().__init__()
        self.notifications: list[Notification] = []

    def notify_changed(self, notification: Notification) -> None:
        self.notifications.append(notification)

    def clear(self) -> None:
        self.notifications = []


class RecordingContentAdapter(EContentAdapter):
    def __init__(self) -> None:
        super().__init__()
        self.notifications: list[Notification] = []
        self.targets_added: list[object] = []
        self.targets_removed: list[object] = []

    def notify_changed(self, notification: Notification) -> None:
        self.notifications.append(notification)
        super().notify_changed(notification)

    def add_adapter(self, notifier: object) -> None:
        self.targets_added.append(notifier)
        super().add_adapter(notifier)  # type: ignore[arg-type]

    def remove_adapter(self, notifier: object) -> None:
        self.targets_removed.append(notifier)
        super().remove_adapter(notifier)  # type: ignore[arg-type]

    def clear(self) -> None:
        self.notifications = []
        self.targets_added = []
        self.targets_removed = []


@pytest.fixture
def model() -> dict[str, object]:
    pkg = EPackage("testpkg", ns_uri="http://test.notify", ns_prefix="test")
    person = EClass("Person")
    pkg.e_classifiers.add(person)

    name_attr = EAttribute("name", EcoreDataTypes.EString)
    person.e_structural_features.add(name_attr)
    age_attr = EAttribute("age", EcoreDataTypes.EInt)
    person.e_structural_features.add(age_attr)

    children_ref = EReference("children", person)
    children_ref.containment = True
    children_ref.upper_bound = -1
    person.e_structural_features.add(children_ref)

    father_ref = EReference("father", person)
    father_ref.containment = False
    person.e_structural_features.add(father_ref)
    father_ref.e_opposite = children_ref  # bidirectional metamodel wiring

    return {
        "pkg": pkg,
        "factory": pkg.e_factory_instance,
        "Person": person,
        "name": name_attr,
        "age": age_attr,
        "children": children_ref,
        "father": father_ref,
    }


class TestNotification:
    def test_create_with_properties(self) -> None:
        notifier: dict[str, object] = {}
        feature = EAttribute("testFeature")
        n = Notification(notifier, NotificationType.SET, feature, "old", "new")
        assert n.get_notifier() is notifier
        assert n.get_event_type() == NotificationType.SET
        assert n.get_feature() is feature
        assert n.get_old_value() == "old"
        assert n.get_new_value() == "new"
        assert n.get_position() == -1

    def test_detect_touch(self) -> None:
        assert Notification({}, NotificationType.SET, None, "same", "same").is_touch() is True
        assert Notification({}, NotificationType.SET, None, "old", "new").is_touch() is False

    def test_detect_reset(self) -> None:
        feature = EAttribute("test", EcoreDataTypes.EString)  # default None
        assert Notification({}, NotificationType.SET, feature, "old", None).is_reset() is True
        assert (
            Notification({}, NotificationType.SET, feature, "old", "other").is_reset() is False
        )
        assert Notification({}, NotificationType.SET, None, "old", "new").is_reset() is False

    def test_store_position(self) -> None:
        n = Notification({}, NotificationType.ADD, None, None, "newItem", 5)
        assert n.get_position() == 5


class TestBasicNotifier:
    def test_add_adapters(self) -> None:
        notifier = BasicNotifier()
        adapter = RecordingAdapter()
        notifier.e_adapter_add(adapter)
        assert adapter in notifier.e_adapters()
        assert adapter.get_target() is notifier

    def test_remove_adapters(self) -> None:
        notifier = BasicNotifier()
        adapter = RecordingAdapter()
        notifier.e_adapter_add(adapter)
        assert notifier.e_adapter_remove(adapter) is True
        assert adapter not in notifier.e_adapters()

    def test_notify_adapters(self) -> None:
        notifier = BasicNotifier()
        adapter = RecordingAdapter()
        notifier.e_adapter_add(adapter)
        n = Notification(notifier, NotificationType.SET, None, "old", "new")
        notifier.e_notify(n)
        assert adapter.notifications == [n]

    def test_respect_deliver(self) -> None:
        notifier = BasicNotifier()
        adapter = RecordingAdapter()
        notifier.e_adapter_add(adapter)
        notifier.e_set_deliver(False)
        notifier.e_notify(Notification(notifier, NotificationType.SET, None, "o", "n"))
        assert adapter.notifications == []

    def test_removing_adapter_notification(self) -> None:
        notifier = BasicNotifier()
        adapter = RecordingAdapter()
        notifier.e_adapter_add(adapter)
        notifier.e_adapter_remove(adapter)
        assert len(adapter.notifications) == 1
        assert adapter.notifications[0].get_event_type() == NotificationType.REMOVING_ADAPTER


class TestEObjectNotifications:
    def test_set_notification(self, model: dict[str, object]) -> None:
        factory = model["factory"]
        assert isinstance(factory, EFactory)
        person = factory.create(model["Person"])  # type: ignore[arg-type]
        adapter = RecordingAdapter()
        person.e_adapter_add(adapter)
        person.e_set(model["name"], "John")  # type: ignore[arg-type]
        assert len(adapter.notifications) == 1
        n = adapter.notifications[0]
        assert n.get_event_type() == NotificationType.SET
        assert n.get_feature() is model["name"]
        assert n.get_old_value() is None
        assert n.get_new_value() == "John"

    def test_set_notification_with_old_value(self, model: dict[str, object]) -> None:
        factory = model["factory"]
        assert isinstance(factory, EFactory)
        person = factory.create(model["Person"])  # type: ignore[arg-type]
        person.e_set(model["name"], "John")  # type: ignore[arg-type]
        adapter = RecordingAdapter()
        person.e_adapter_add(adapter)
        person.e_set(model["name"], "Jane")  # type: ignore[arg-type]
        assert adapter.notifications[0].get_old_value() == "John"
        assert adapter.notifications[0].get_new_value() == "Jane"

    def test_unset_notification(self, model: dict[str, object]) -> None:
        factory = model["factory"]
        assert isinstance(factory, EFactory)
        person = factory.create(model["Person"])  # type: ignore[arg-type]
        person.e_set(model["name"], "John")  # type: ignore[arg-type]
        adapter = RecordingAdapter()
        person.e_adapter_add(adapter)
        person.e_unset(model["name"])  # type: ignore[arg-type]
        assert len(adapter.notifications) == 1
        n = adapter.notifications[0]
        assert n.get_event_type() == NotificationType.UNSET
        assert n.get_old_value() == "John"

    def test_no_notification_when_delivery_disabled(self, model: dict[str, object]) -> None:
        factory = model["factory"]
        assert isinstance(factory, EFactory)
        person = factory.create(model["Person"])  # type: ignore[arg-type]
        adapter = RecordingAdapter()
        person.e_adapter_add(adapter)
        person.e_set_deliver(False)
        person.e_set(model["name"], "John")  # type: ignore[arg-type]
        assert adapter.notifications == []


class TestEContentAdapter:
    def _factory(self, model: dict[str, object]) -> EFactory:
        factory = model["factory"]
        assert isinstance(factory, EFactory)
        return factory

    def test_attaches_to_contained_objects(self, model: dict[str, object]) -> None:
        factory = self._factory(model)
        parent = factory.create(model["Person"])  # type: ignore[arg-type]
        child = factory.create(model["Person"])  # type: ignore[arg-type]
        parent.e_get(model["children"]).add(child)  # type: ignore[arg-type]

        adapter = RecordingContentAdapter()
        parent.e_adapter_add(adapter)

        assert adapter in parent.e_adapters()
        assert adapter in child.e_adapters()

    def test_attaches_to_newly_added_children(self, model: dict[str, object]) -> None:
        factory = self._factory(model)
        parent = factory.create(model["Person"])  # type: ignore[arg-type]
        adapter = RecordingContentAdapter()
        parent.e_adapter_add(adapter)
        adapter.clear()

        child = factory.create(model["Person"])  # type: ignore[arg-type]
        parent.e_get(model["children"]).add(child)  # type: ignore[arg-type]

        # automatic: the containment list fired ADD, adapter followed the child
        assert child in adapter.targets_added
        assert adapter in child.e_adapters()

    def test_receives_notifications_from_children(self, model: dict[str, object]) -> None:
        factory = self._factory(model)
        parent = factory.create(model["Person"])  # type: ignore[arg-type]
        child = factory.create(model["Person"])  # type: ignore[arg-type]
        parent.e_get(model["children"]).add(child)  # type: ignore[arg-type]

        adapter = RecordingContentAdapter()
        parent.e_adapter_add(adapter)
        adapter.clear()

        child.e_set(model["name"], "ChildName")  # type: ignore[arg-type]
        assert len(adapter.notifications) == 1
        assert adapter.notifications[0].get_notifier() is child
        assert adapter.notifications[0].get_new_value() == "ChildName"

    def test_deeply_nested_containment(self, model: dict[str, object]) -> None:
        factory = self._factory(model)
        gp = factory.create(model["Person"])  # type: ignore[arg-type]
        parent = factory.create(model["Person"])  # type: ignore[arg-type]
        child = factory.create(model["Person"])  # type: ignore[arg-type]
        gp.e_get(model["children"]).add(parent)  # type: ignore[arg-type]
        parent.e_get(model["children"]).add(child)  # type: ignore[arg-type]

        adapter = RecordingContentAdapter()
        gp.e_adapter_add(adapter)

        assert adapter in gp.e_adapters()
        assert adapter in parent.e_adapters()
        assert adapter in child.e_adapters()


class TestAdapterIsAdapterForType:
    def test_returns_false_by_default(self) -> None:
        adapter = RecordingAdapter()
        assert adapter.is_adapter_for_type("someType") is False
        assert adapter.is_adapter_for_type(123) is False
