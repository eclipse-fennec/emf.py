"""Tests for the isinstance-based type guards (Phase 7)."""

from __future__ import annotations

from emf import EAttribute, EClass, EcoreDataTypes, EPackage, EReference
from emf.util import (
    as_instance_of,
    filter_by_type,
    is_eattribute,
    is_eclass,
    is_eclassifier,
    is_edatatype,
    is_eobject,
    is_epackage,
    is_ereference,
    is_instance_of,
)


def test_basic_guards() -> None:
    pkg = EPackage("p", ns_uri="http://p")
    cls = EClass("C")
    attr = EAttribute("a", EcoreDataTypes.EString)
    ref = EReference("r", cls)
    pkg.e_classifiers.add(cls)

    assert is_epackage(pkg)
    assert is_eclass(cls)
    assert is_eclassifier(cls)
    assert is_edatatype(EcoreDataTypes.EString)
    assert is_eattribute(attr)
    assert is_ereference(ref)
    assert not is_eclass(attr)
    assert not is_eattribute(ref)
    assert not is_edatatype(cls)


def test_is_eobject_on_instance() -> None:
    cls = EClass("C")
    EPackage("p", ns_uri="http://p").e_classifiers.add(cls)
    obj = cls.e_package.e_factory_instance.create(cls)  # type: ignore[union-attr]
    assert is_eobject(obj)
    assert not is_eobject("not an object")


def test_is_instance_of_with_inheritance() -> None:
    pkg = EPackage("p", ns_uri="http://p")
    animal = EClass("Animal", abstract=True)
    dog = EClass("Dog")
    dog.e_super_types.append(animal)
    pkg.e_classifiers.add(animal)
    pkg.e_classifiers.add(dog)
    rex = pkg.e_factory_instance.create(dog)
    assert is_instance_of(rex, dog) is True
    assert is_instance_of(rex, animal) is True
    assert is_instance_of(None, dog) is False
    assert as_instance_of(rex, animal) is rex
    assert as_instance_of(rex, EClass("Other")) is None


def test_filter_by_type() -> None:
    pkg = EPackage("p", ns_uri="http://p")
    a = EClass("A")
    b = EClass("B")
    pkg.e_classifiers.add(a)
    pkg.e_classifiers.add(b)
    objs = [
        pkg.e_factory_instance.create(a),
        pkg.e_factory_instance.create(b),
        pkg.e_factory_instance.create(a),
    ]
    assert len(filter_by_type(objs, a)) == 2
