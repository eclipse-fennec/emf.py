"""Port of ``tests/Persistence.test.ts`` — XMI save/load of a Person/Car model.

Bidirectional (instance-level opposite) and ``EcoreUtil.resolveAll`` cases are
skipped: opposite maintenance is a deferred feature and EcoreUtil arrives in
Phase 7.
"""

from __future__ import annotations

import pytest

from emf import (
    ECORE_NS_URI,
    URI,
    BasicResourceSet,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EObject,
    EOperation,
    EPackage,
    EProxyImpl,
    EReference,
    XMIResource,
    get_ecore_package,
)


class PersistenceModel:
    def __init__(self) -> None:
        self.resource_set = BasicResourceSet()
        self.resource_set.get_package_registry().set(ECORE_NS_URI, get_ecore_package())

        pack = EPackage("pack", ns_uri="http://mypack", ns_prefix="pack")
        s = EcoreDataTypes.EString

        self.Person = EClass("Person")
        self.Car = EClass("Car")
        self.Person.e_structural_features.add(EAttribute("name", s))
        children = EReference("children", self.Person)
        children.upper_bound = -1
        father = EReference("father", self.Person)
        children.e_opposite = father
        self.Person.e_structural_features.add(children)
        self.Person.e_structural_features.add(father)
        cars = EReference("cars", self.Car)
        cars.containment = True
        cars.upper_bound = -1
        self.Person.e_structural_features.add(cars)
        self.Car.e_structural_features.add(EAttribute("brand", s))
        pack.e_classifiers.add(self.Person)
        pack.e_classifiers.add(self.Car)
        self.resource_set.get_package_registry().set("http://mypack", pack)
        self.pack = pack
        self.children = children
        self.cars = cars
        self.name = self.Person.get_e_structural_feature("name")
        self.brand = self.Car.get_e_structural_feature("brand")

    def new_person(self, name: str) -> EObject:
        p = self.pack.e_factory_instance.create(self.Person)
        p.e_set(self.name, name)
        return p

    def new_car(self, brand: str) -> EObject:
        c = self.pack.e_factory_instance.create(self.Car)
        c.e_set(self.brand, brand)
        return c

    def resource(self, uri: str) -> XMIResource:
        res = XMIResource(URI.create_uri(uri))
        res.set_resource_set(self.resource_set)
        return res


@pytest.fixture
def m() -> PersistenceModel:
    return PersistenceModel()


class TestSingleResource:
    def test_save_and_load(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        mary = m.new_person("Mary")
        herbie = m.new_car("vw")
        john.e_get(m.children).add(mary)
        john.e_get(m.cars).add(herbie)

        res = m.resource("test://model.xmi")
        res.get_contents().add(john)
        res.get_contents().add(mary)
        xml = res.save_to_string()
        assert 'name="John"' in xml
        assert 'brand="vw"' in xml
        assert "children=" in xml

        res2 = m.resource("test://model.xmi")
        res2.load_from_string(xml)
        assert res2.get_errors() == []
        loaded_john = res2.get_contents().get(0)
        loaded_mary = res2.get_contents().get(1)
        assert loaded_john.e_get(m.name) == "John"
        assert loaded_mary.e_get(m.name) == "Mary"
        assert loaded_john.e_get(m.cars).get(0).e_get(m.brand) == "vw"
        assert loaded_john.e_get(m.children).get(0) is loaded_mary


class TestContainmentHierarchy:
    def test_econtainer_for_contained(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        herbie = m.new_car("vw")
        john.e_get(m.cars).add(herbie)
        assert herbie.e_container() is john

        res = m.resource("test://model.xmi")
        res.get_contents().add(john)
        res2 = m.resource("test://model.xmi")
        res2.load_from_string(res.save_to_string())
        loaded_john = res2.get_contents().get(0)
        loaded_car = loaded_john.e_get(m.cars).get(0)
        assert loaded_car.e_container() is loaded_john


class TestCrossResource:
    def test_save_cross_resource_reference(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        mary = m.new_person("Mary")
        john.e_get(m.children).add(mary)

        john_res = m.resource("test://john.xmi")
        john_res.get_contents().add(john)
        mary_res = m.resource("test://mary.xmi")
        mary_res.get_contents().add(mary)

        assert john.e_resource() is john_res
        assert mary.e_resource() is mary_res

        john_xml = john_res.save_to_string()
        assert 'name="John"' in john_xml
        assert "<children href=" in john_xml
        assert "mary.xmi" in john_xml
        assert 'name="Mary"' in mary_res.save_to_string()

    def test_load_cross_resource_creates_proxy(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        mary = m.new_person("Mary")
        john.e_get(m.children).add(mary)
        john_res = m.resource("test://john.xmi")
        john_res.get_contents().add(john)
        mary_res = m.resource("test://mary.xmi")
        mary_res.get_contents().add(mary)
        john_xml = john_res.save_to_string()

        load_rs = BasicResourceSet()
        load_rs.get_package_registry().set("http://mypack", m.pack)
        load_rs.get_package_registry().set(ECORE_NS_URI, get_ecore_package())
        loaded = XMIResource(URI.create_uri("test://john.xmi"))
        loaded.set_resource_set(load_rs)
        loaded.load_from_string(john_xml)
        assert loaded.get_contents().get(0).e_get(m.name) == "John"
        # mary is in another (unloaded) resource → child is a proxy
        child = loaded.get_contents().get(0).e_get(m.children).get(0)
        assert isinstance(child, EProxyImpl)


class TestOperationReference:
    """Regression for issue #4: a saved href to a nested EOperation
    (``http://mypack#//Person/leave``) must resolve back to the operation
    itself, not to its containing ``Person`` classifier."""

    def test_save_and_reload_operation_reference(self, m: PersistenceModel) -> None:
        leave = EOperation("leave")
        m.Person.e_operations.add(leave)

        e_operation_class = get_ecore_package().get_e_classifier("EOperation")
        favorite_operation = EReference("favoriteOperation", e_operation_class)
        m.Car.e_structural_features.add(favorite_operation)

        herbie = m.new_car("vw")
        herbie.e_set(favorite_operation, leave)

        res = m.resource("test://car.xmi")
        res.get_contents().add(herbie)
        xml = res.save_to_string()
        assert "http://mypack#//Person/leave" in xml

        load_rs = BasicResourceSet()
        load_rs.get_package_registry().set("http://mypack", m.pack)
        load_rs.get_package_registry().set(ECORE_NS_URI, get_ecore_package())
        loaded = XMIResource(URI.create_uri("test://car.xmi"))
        loaded.set_resource_set(load_rs)
        loaded.load_from_string(xml)
        assert loaded.get_errors() == []

        loaded_car = loaded.get_contents().get(0)
        assert loaded_car.e_get(favorite_operation) is leave


class TestEmptyAndNull:
    def test_empty_many_reference(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        res = m.resource("test://model.xmi")
        res.get_contents().add(john)
        xml = res.save_to_string()
        assert "children=" not in xml
        assert "<cars" not in xml

    def test_null_single_reference(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        res = m.resource("test://model.xmi")
        res.get_contents().add(john)
        assert "father=" not in res.save_to_string()


class TestRoundTripIntegrity:
    def test_preserve_all_data(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        herbie = m.new_car("vw")
        beetle = m.new_car("Beetle")
        john.e_get(m.cars).add(herbie)
        john.e_get(m.cars).add(beetle)

        res = m.resource("test://model.xmi")
        res.get_contents().add(john)
        xml = res.save_to_string()

        res2 = m.resource("test://model.xmi")
        res2.load_from_string(xml)
        loaded = res2.get_contents().get(0)
        assert loaded.e_get(m.name) == "John"
        cars = list(loaded.e_get(m.cars))
        assert [c.e_get(m.brand) for c in cars] == ["vw", "Beetle"]


class TestBidirectional:
    def test_maintain_opposite_on_add(self, m: PersistenceModel) -> None:
        john = m.new_person("John")
        mary = m.new_person("Mary")
        john.e_get(m.children).add(mary)
        father = m.Person.get_e_structural_feature("father")
        assert mary.e_get(father) is john

# Cross-resource proxy resolution via EcoreUtil.resolve_all is covered in
# tests/test_ecore_util.py::test_resolve_all_cross_resource.
