"""Tests for EcoreUtil (Phase 7) — including cross-resource ``resolve_all``."""

from __future__ import annotations

import pytest

from emf import (
    ECORE_NS_URI,
    URI,
    BasicResourceSet,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EcoreUtil,
    EObject,
    EPackage,
    EProxyImpl,
    EReference,
    XMIResource,
    get_ecore_package,
)


@pytest.fixture
def model() -> dict[str, object]:
    pkg = EPackage("pack", ns_uri="http://mypack", ns_prefix="pack")
    Animal = EClass("Animal", abstract=True)
    Animal.e_structural_features.add(EAttribute("name", EcoreDataTypes.EString))
    Dog = EClass("Dog")
    Dog.e_super_types.append(Animal)
    Owner = EClass("Owner")
    pets = EReference("pets", Animal)
    pets.containment = True
    pets.upper_bound = -1
    Owner.e_structural_features.add(pets)
    friend = EReference("friend", Owner)
    Owner.e_structural_features.add(friend)
    for c in (Animal, Dog, Owner):
        pkg.e_classifiers.add(c)
    rs = BasicResourceSet()
    rs.get_package_registry().set(ECORE_NS_URI, get_ecore_package())
    rs.get_package_registry().set("http://mypack", pkg)
    return {"pkg": pkg, "Animal": Animal, "Dog": Dog, "Owner": Owner, "pets": pets,
            "friend": friend, "rs": rs}


def test_create() -> None:
    eclass = EClass("X")
    pkg = EPackage("p", ns_uri="http://p")
    pkg.e_classifiers.add(eclass)
    obj = EcoreUtil.create(eclass)
    assert isinstance(obj, EObject)
    assert obj.e_class() is eclass


def test_is_super_type_of_and_is_instance(model: dict[str, object]) -> None:
    animal = model["Animal"]
    dog = model["Dog"]
    assert isinstance(animal, EClass) and isinstance(dog, EClass)
    assert EcoreUtil.is_super_type_of(animal, dog) is True
    assert EcoreUtil.is_super_type_of(dog, animal) is False
    instance = EcoreUtil.create(dog)
    assert EcoreUtil.is_instance(instance, dog) is True
    assert EcoreUtil.is_instance(instance, animal) is True


def test_root_container_and_ancestor(model: dict[str, object]) -> None:
    owner = EcoreUtil.create(model["Owner"])  # type: ignore[arg-type]
    dog = EcoreUtil.create(model["Dog"])  # type: ignore[arg-type]
    owner.e_get(model["pets"]).add(dog)  # type: ignore[arg-type]
    assert EcoreUtil.get_root_container(dog) is owner
    assert EcoreUtil.is_ancestor(owner, dog) is True
    assert EcoreUtil.is_ancestor(dog, owner) is False


def test_copy_copies_attributes(model: dict[str, object]) -> None:
    dog = EcoreUtil.create(model["Dog"])  # type: ignore[arg-type]
    name_attr = model["Dog"].get_e_structural_feature("name")  # type: ignore[union-attr]
    dog.e_set(name_attr, "Rex")
    copy = EcoreUtil.copy(dog)
    assert copy is not dog
    assert copy.e_get(name_attr) == "Rex"


def test_get_all_contents(model: dict[str, object]) -> None:
    rs = model["rs"]
    assert isinstance(rs, BasicResourceSet)
    res = XMIResource(URI.create_uri("test://m.xmi"))
    res.set_resource_set(rs)
    owner = EcoreUtil.create(model["Owner"])  # type: ignore[arg-type]
    d1 = EcoreUtil.create(model["Dog"])  # type: ignore[arg-type]
    d2 = EcoreUtil.create(model["Dog"])  # type: ignore[arg-type]
    owner.e_get(model["pets"]).add(d1)  # type: ignore[arg-type]
    owner.e_get(model["pets"]).add(d2)  # type: ignore[arg-type]
    res.get_contents().add(owner)
    dogs = EcoreUtil.get_all_contents(res, model["Dog"])  # type: ignore[arg-type]
    assert len(dogs) == 2


def test_resolve_all_cross_resource(model: dict[str, object]) -> None:
    pkg = model["pkg"]
    rs = model["rs"]
    owner_cls = model["Owner"]
    friend = model["friend"]
    assert isinstance(pkg, EPackage) and isinstance(rs, BasicResourceSet)

    # res2 holds the real target object (registered in the resource set).
    o2 = EcoreUtil.create(owner_cls)  # type: ignore[arg-type]
    res2 = XMIResource(URI.create_uri("test://o2.xmi"))
    res2.set_resource_set(rs)
    res2.get_contents().add(o2)

    # res1 holds o1, whose `friend` is an unresolved cross-document proxy.
    o1 = EcoreUtil.create(owner_cls)  # type: ignore[arg-type]
    res1 = XMIResource(URI.create_uri("test://o1.xmi"))
    res1.set_resource_set(rs)
    res1.get_contents().add(o1)
    proxy = EProxyImpl(URI.create_uri("test://o2.xmi#/0"))
    proxy.e_set_resource(res1)
    o1.e_set(friend, proxy)  # type: ignore[arg-type]

    # With resolve=False the raw proxy is returned; resolve_all (or a plain
    # resolving e_get) replaces it with the real target.
    assert isinstance(o1.e_get(friend, resolve=False), EProxyImpl)  # type: ignore[arg-type]

    EcoreUtil.resolve_all(res1)
    assert o1.e_get(friend) is o2  # type: ignore[arg-type]

