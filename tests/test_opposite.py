"""Instance-level opposite (bidirectional reference) maintenance.

Mirrors EMF ``eInverseAdd``/``eInverseRemove`` semantics: changing one side of a
bidirectional reference keeps the other side consistent, including reparenting
(stealing) when a single-valued side is reassigned.
"""

from __future__ import annotations

from typing import Any

import pytest

from emf import EClass, EObject, EPackage, EReference


@pytest.fixture
def m() -> dict[str, Any]:
    pkg = EPackage("p", ns_uri="http://p", ns_prefix="p")
    person = EClass("Person")

    children = EReference("children", person)
    children.upper_bound = -1
    father = EReference("father", person)
    children.e_opposite = father  # also sets father.e_opposite = children
    person.e_structural_features.add(children)
    person.e_structural_features.add(father)

    # symmetric many <-> many
    friends = EReference("friends", person)
    friends.upper_bound = -1
    friends.e_opposite = friends
    person.e_structural_features.add(friends)

    pkg.e_classifiers.add(person)
    factory = pkg.e_factory_instance
    return {
        "person": person,
        "children": children,
        "father": father,
        "friends": friends,
        "new": lambda: factory.create(person),
    }


def _children(obj: EObject, m: dict[str, Any]) -> list[EObject]:
    return list(obj.e_get(m["children"]))


class TestSingleToMany:
    def test_set_single_adds_to_many(self, m: dict[str, Any]) -> None:
        john, mary = m["new"](), m["new"]()
        mary.e_set(m["father"], john)
        assert _children(john, m) == [mary]

    def test_set_single_to_none_removes_from_many(self, m: dict[str, Any]) -> None:
        john, mary = m["new"](), m["new"]()
        mary.e_set(m["father"], john)
        mary.e_set(m["father"], None)
        assert _children(john, m) == []
        assert mary.e_get(m["father"]) is None

    def test_reassign_single_steals(self, m: dict[str, Any]) -> None:
        john, alice, mary = m["new"](), m["new"](), m["new"]()
        mary.e_set(m["father"], john)
        mary.e_set(m["father"], alice)
        assert _children(john, m) == []
        assert _children(alice, m) == [mary]
        assert mary.e_get(m["father"]) is alice


class TestManyToSingle:
    def test_add_to_many_sets_single(self, m: dict[str, Any]) -> None:
        john, bob = m["new"](), m["new"]()
        john.e_get(m["children"]).add(bob)
        assert bob.e_get(m["father"]) is john

    def test_remove_from_many_clears_single(self, m: dict[str, Any]) -> None:
        john, bob = m["new"](), m["new"]()
        john.e_get(m["children"]).add(bob)
        john.e_get(m["children"]).remove(bob)
        assert bob.e_get(m["father"]) is None

    def test_add_to_many_steals_from_old_parent(self, m: dict[str, Any]) -> None:
        john, alice, mary = m["new"](), m["new"](), m["new"]()
        john.e_get(m["children"]).add(mary)
        alice.e_get(m["children"]).add(mary)
        assert _children(john, m) == []
        assert _children(alice, m) == [mary]
        assert mary.e_get(m["father"]) is alice


class TestManyToMany:
    def test_symmetric_add(self, m: dict[str, Any]) -> None:
        a, b = m["new"](), m["new"]()
        a.e_get(m["friends"]).add(b)
        assert b in list(a.e_get(m["friends"]))
        assert a in list(b.e_get(m["friends"]))

    def test_symmetric_remove(self, m: dict[str, Any]) -> None:
        a, b = m["new"](), m["new"]()
        a.e_get(m["friends"]).add(b)
        a.e_get(m["friends"]).remove(b)
        assert list(a.e_get(m["friends"])) == []
        assert list(b.e_get(m["friends"])) == []
