"""Port of ``tests/EMap.test.ts`` — map operations + entry containment.

The TS suite builds the entry class via the Ecore registry (``getEcorePackage``,
``EStringToStringMapEntry``), which arrives with the Phase 2 bootstrap. Here the
entry class is built by hand so the map can be exercised already; the
registry-wired variant is added in Phase 2.
"""

from __future__ import annotations

import pytest

from emf import (
    DynamicEObject,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EMap,
    EObject,
    EPackage,
    EReference,
)


def _entry_eclass() -> EClass:
    entry = EClass("EStringToStringMapEntry")
    entry.e_structural_features.add(EAttribute("key", EcoreDataTypes.EString))
    entry.e_structural_features.add(EAttribute("value", EcoreDataTypes.EString))
    return entry


@pytest.fixture
def details() -> EMap[str, str]:
    pkg = EPackage("test", ns_uri="http://example.com/test", ns_prefix="t")
    entry = _entry_eclass()
    annotation_class = EClass("EAnnotation")
    pkg.e_classifiers.add(entry)
    pkg.e_classifiers.add(annotation_class)

    details_feature = EReference("details", entry)
    details_feature.containment = True
    details_feature.upper_bound = -1
    annotation_class.e_structural_features.add(details_feature)

    owner = DynamicEObject(annotation_class)
    return EMap(owner, details_feature, entry)


class TestEListCompatibility:
    def test_size_and_is_empty(self, details: EMap[str, str]) -> None:
        assert details.size() == 0
        assert details.is_empty() is True

    def test_add_and_remove(self, details: EMap[str, str]) -> None:
        details.put_by_key("k", "v")
        entry = details.get(0)
        assert details.size() == 1
        assert details.contains(entry) is True
        details.remove(entry)
        assert details.size() == 0

    def test_native_index_access(self, details: EMap[str, str]) -> None:
        details.put_by_key("a", "alpha")
        assert details[0] is details.get(0)


class TestContainment:
    def test_sets_econtainer_on_entries(self, details: EMap[str, str]) -> None:
        details.put_by_key("name", "test")
        entry = details.get(0)
        assert isinstance(entry, EObject)
        assert entry.e_container() is details.get_owner()

    def test_clears_econtainer_on_removed_entries(self, details: EMap[str, str]) -> None:
        details.put_by_key("name", "test")
        entry = details.get(0)
        details.remove(entry)
        assert entry.e_container() is None


class TestMapOperations:
    def test_put_and_get_by_key(self, details: EMap[str, str]) -> None:
        assert details.put_by_key("key1", "value1") is None
        assert details.get_by_key("key1") == "value1"

    def test_put_updates_existing_key(self, details: EMap[str, str]) -> None:
        details.put_by_key("key1", "value1")
        old = details.put_by_key("key1", "value2")
        assert old == "value1"
        assert details.get_by_key("key1") == "value2"
        assert details.size() == 1

    def test_remove_by_key(self, details: EMap[str, str]) -> None:
        details.put_by_key("key1", "value1")
        assert details.remove_by_key("key1") == "value1"
        assert details.get_by_key("key1") is None
        assert details.size() == 0

    def test_remove_by_key_missing(self, details: EMap[str, str]) -> None:
        assert details.remove_by_key("nonexistent") is None

    def test_contains_key(self, details: EMap[str, str]) -> None:
        details.put_by_key("key1", "value1")
        assert details.contains_key("key1") is True
        assert details.contains_key("key2") is False

    def test_contains_value(self, details: EMap[str, str]) -> None:
        details.put_by_key("key1", "value1")
        assert details.contains_value("value1") is True
        assert details.contains_value("value2") is False

    def test_keys(self, details: EMap[str, str]) -> None:
        details.put_by_key("a", "1")
        details.put_by_key("b", "2")
        assert sorted(details.keys()) == ["a", "b"]

    def test_map_values(self, details: EMap[str, str]) -> None:
        details.put_by_key("a", "1")
        details.put_by_key("b", "2")
        assert sorted(details.map_values()) == ["1", "2"]

    def test_to_map(self, details: EMap[str, str]) -> None:
        details.put_by_key("name", "John")
        details.put_by_key("age", "30")
        as_dict = details.to_map()
        assert as_dict == {"name": "John", "age": "30"}

    def test_clear(self, details: EMap[str, str]) -> None:
        details.put_by_key("a", "1")
        details.put_by_key("b", "2")
        details.clear()
        assert details.size() == 0
        assert details.contains_key("a") is False


class TestIndexUpdateOnListMutation:
    def test_index_updates_when_entry_added_via_list(self, details: EMap[str, str]) -> None:
        entry = details._new_entry()  # type: ignore[attr-defined]
        entry.e_set(details._key_feature, "listKey")  # type: ignore[attr-defined]
        entry.e_set(details._value_feature, "listValue")  # type: ignore[attr-defined]
        details.add(entry)
        assert details.get_by_key("listKey") == "listValue"

    def test_index_updates_when_entry_removed_via_list(self, details: EMap[str, str]) -> None:
        details.put_by_key("x", "y")
        entry = details.get(0)
        details.remove(entry)
        assert details.contains_key("x") is False
