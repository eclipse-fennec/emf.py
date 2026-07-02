"""Port of ``tests/EObject.test.ts`` — reflective API + containment on a Person model."""

from __future__ import annotations

import pytest

from emf import (
    DynamicEObject,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EPackage,
    EReference,
)


@pytest.fixture
def person() -> dict[str, object]:
    person_class = EClass("Person")
    name_attr = EAttribute("name", EcoreDataTypes.EString)
    age_attr = EAttribute("age", EcoreDataTypes.EInt)
    person_class.e_structural_features.add(name_attr)
    person_class.e_structural_features.add(age_attr)

    children_ref = EReference("children", person_class)
    children_ref.upper_bound = -1
    children_ref.containment = True
    person_class.e_structural_features.add(children_ref)

    pkg = EPackage("person", ns_uri="http://example.com/person", ns_prefix="person")
    pkg.e_classifiers.add(person_class)
    return {
        "pkg": pkg,
        "Person": person_class,
        "name": name_attr,
        "age": age_attr,
        "children": children_ref,
    }


def _factory(person: dict[str, object]):  # type: ignore[no-untyped-def]
    pkg = person["pkg"]
    assert isinstance(pkg, EPackage)
    return pkg.e_factory_instance


class TestEGetESet:
    def test_get_and_set_attribute_values(self, person: dict[str, object]) -> None:
        obj = _factory(person).create(person["Person"])  # type: ignore[arg-type]
        obj.e_set(person["name"], "Alice")  # type: ignore[arg-type]
        assert obj.e_get(person["name"]) == "Alice"  # type: ignore[arg-type]
        obj.e_set(person["age"], 30)  # type: ignore[arg-type]
        assert obj.e_get(person["age"]) == 30  # type: ignore[arg-type]

    def test_default_values_for_unset_attributes(self, person: dict[str, object]) -> None:
        obj = _factory(person).create(person["Person"])  # type: ignore[arg-type]
        assert obj.e_get(person["name"]) is None  # type: ignore[arg-type]
        assert obj.e_get(person["age"]) == 0  # type: ignore[arg-type]


class TestEIsSetEUnset:
    def test_track_whether_features_are_set(self, person: dict[str, object]) -> None:
        obj = _factory(person).create(person["Person"])  # type: ignore[arg-type]
        assert obj.e_is_set(person["name"]) is False  # type: ignore[arg-type]
        obj.e_set(person["name"], "Bob")  # type: ignore[arg-type]
        assert obj.e_is_set(person["name"]) is True  # type: ignore[arg-type]
        obj.e_unset(person["name"])  # type: ignore[arg-type]
        assert obj.e_is_set(person["name"]) is False  # type: ignore[arg-type]


class TestContainer:
    def test_track_container_relationships(self, person: dict[str, object]) -> None:
        factory = _factory(person)
        parent = factory.create(person["Person"])  # type: ignore[arg-type]
        child = factory.create(person["Person"])  # type: ignore[arg-type]
        parent.e_get(person["children"]).add(child)  # type: ignore[arg-type]
        assert child.e_container() is parent
        assert child.e_containment_feature() is person["children"]

    def test_null_for_root_objects(self, person: dict[str, object]) -> None:
        obj = _factory(person).create(person["Person"])  # type: ignore[arg-type]
        assert obj.e_container() is None
        assert obj.e_containment_feature() is None


class TestEContents:
    def test_returns_direct_children(self, person: dict[str, object]) -> None:
        factory = _factory(person)
        parent = factory.create(person["Person"])  # type: ignore[arg-type]
        c1 = factory.create(person["Person"])  # type: ignore[arg-type]
        c2 = factory.create(person["Person"])  # type: ignore[arg-type]
        children = parent.e_get(person["children"])  # type: ignore[arg-type]
        children.add(c1)
        children.add(c2)
        contents = parent.e_contents()
        assert len(contents) == 2
        assert c1 in contents
        assert c2 in contents

    def test_empty_for_objects_without_children(self, person: dict[str, object]) -> None:
        obj = _factory(person).create(person["Person"])  # type: ignore[arg-type]
        assert len(obj.e_contents()) == 0


class TestEAllContents:
    def test_returns_all_descendants(self, person: dict[str, object]) -> None:
        factory = _factory(person)
        grandparent = factory.create(person["Person"])  # type: ignore[arg-type]
        parent = factory.create(person["Person"])  # type: ignore[arg-type]
        child = factory.create(person["Person"])  # type: ignore[arg-type]
        grandparent.e_get(person["children"]).add(parent)  # type: ignore[arg-type]
        parent.e_get(person["children"]).add(child)  # type: ignore[arg-type]
        all_contents = list(grandparent.e_all_contents())
        assert len(all_contents) == 2
        assert parent in all_contents
        assert child in all_contents


class TestEClass:
    def test_returns_objects_class(self, person: dict[str, object]) -> None:
        obj = _factory(person).create(person["Person"])  # type: ignore[arg-type]
        assert obj.e_class() is person["Person"]


class TestDynamicEObject:
    def test_create_instances_without_factory(self, person: dict[str, object]) -> None:
        person_class = person["Person"]
        assert isinstance(person_class, EClass)
        obj = DynamicEObject(person_class)
        assert obj.e_class() is person_class
        obj.e_set(person["name"], "Dynamic")  # type: ignore[arg-type]
        assert obj.e_get(person["name"]) == "Dynamic"  # type: ignore[arg-type]
