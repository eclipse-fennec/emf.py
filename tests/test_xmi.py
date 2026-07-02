"""Port of ``tests/XMI.test.ts`` + ``XMISave.test.ts`` + ``XMILoad.test.ts``.

Save assertions use substring checks (like the TS suite). Load tests exercise
the reflective Ecore metamodel: ``.ecore`` documents build EPackage/EClass/…
instances and resolve ``eType`` references.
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
    EPackage,
    EReference,
    XMIResource,
    XMIResourceFactory,
    get_ecore_package,
)

ECORE_HEADER = (
    'xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
    'xmlns:ecore="http://www.eclipse.org/emf/2002/Ecore"'
)


# ── Save model ────────────────────────────────────────────────────────


@pytest.fixture
def save_model() -> dict[str, object]:
    rs = BasicResourceSet()
    pkg = EPackage("test", ns_uri="http://test.com/model", ns_prefix="test")
    Person = EClass("Person")
    Address = EClass("Address")
    Person.e_structural_features.add(EAttribute("name", EcoreDataTypes.EString))
    Person.e_structural_features.add(EAttribute("age", EcoreDataTypes.EInt))
    Address.e_structural_features.add(EAttribute("street", EcoreDataTypes.EString))
    Address.e_structural_features.add(EAttribute("city", EcoreDataTypes.EString))
    addresses = EReference("addresses", Address)
    addresses.containment = True
    addresses.upper_bound = -1
    Person.e_structural_features.add(addresses)
    primary = EReference("primaryAddress", Address)
    Person.e_structural_features.add(primary)
    pkg.e_classifiers.add(Person)
    pkg.e_classifiers.add(Address)
    rs.get_package_registry().set("http://test.com/model", pkg)
    return {"rs": rs, "pkg": pkg, "Person": Person, "Address": Address}


def _f(cls: object, name: str) -> object:
    assert isinstance(cls, EClass)
    feature = cls.get_e_structural_feature(name)
    assert feature is not None
    return feature


class TestXMIResource:
    def test_create(self) -> None:
        res = XMIResource(URI.create_uri("test://m.xmi"))
        assert res.get_uri() is not None

    def test_created_by_factory(self) -> None:
        res = XMIResourceFactory().create_resource(URI.create_uri("test://m.xmi"))
        assert isinstance(res, XMIResource)

    def test_track_ids(self) -> None:
        res = XMIResource(URI.create_uri("test://m.xmi"))
        pkg = get_ecore_package()
        obj = pkg.e_factory_instance.create(pkg.eclass_class)
        res.set_id(obj, "id1")
        assert res.get_id(obj) == "id1"
        assert res.get_e_object("id1") is obj


class TestSave:
    def _resource(self, m: dict[str, object]) -> XMIResource:
        res = XMIResource(URI.create_uri("test://model.xmi"))
        res.set_resource_set(m["rs"])  # type: ignore[arg-type]
        return res

    def test_simple_attributes(self, save_model: dict[str, object]) -> None:
        res = self._resource(save_model)
        pkg = save_model["pkg"]
        assert isinstance(pkg, EPackage)
        person = pkg.e_factory_instance.create(save_model["Person"])  # type: ignore[arg-type]
        person.e_set(_f(save_model["Person"], "name"), "John Doe")
        person.e_set(_f(save_model["Person"], "age"), 30)
        res.get_contents().add(person)
        xml = res.save_to_string()
        assert '<?xml version="1.0" encoding="UTF-8"?>' in xml
        assert 'name="John Doe"' in xml
        assert 'age="30"' in xml
        assert 'xmlns:test="http://test.com/model"' in xml
        assert "<test:Person" in xml

    def test_containment(self, save_model: dict[str, object]) -> None:
        res = self._resource(save_model)
        pkg = save_model["pkg"]
        assert isinstance(pkg, EPackage)
        person = pkg.e_factory_instance.create(save_model["Person"])  # type: ignore[arg-type]
        a1 = pkg.e_factory_instance.create(save_model["Address"])  # type: ignore[arg-type]
        a1.e_set(_f(save_model["Address"], "city"), "Berlin")
        person.e_get(_f(save_model["Person"], "addresses")).add(a1)
        res.get_contents().add(person)
        xml = res.save_to_string()
        assert "<addresses" in xml
        assert 'city="Berlin"' in xml

    def test_non_containment_href(self, save_model: dict[str, object]) -> None:
        res = self._resource(save_model)
        pkg = save_model["pkg"]
        assert isinstance(pkg, EPackage)
        person = pkg.e_factory_instance.create(save_model["Person"])  # type: ignore[arg-type]
        home = pkg.e_factory_instance.create(save_model["Address"])  # type: ignore[arg-type]
        home.e_set(_f(save_model["Address"], "street"), "789 Home Rd")
        person.e_get(_f(save_model["Person"], "addresses")).add(home)
        person.e_set(_f(save_model["Person"], "primaryAddress"), home)
        res.get_contents().add(person)
        res.set_id(home, "home_addr")
        xml = res.save_to_string()
        assert "primaryAddress=" in xml
        assert 'street="789 Home Rd"' in xml

    def test_single_root_no_wrapper(self, save_model: dict[str, object]) -> None:
        res = self._resource(save_model)
        pkg = save_model["pkg"]
        assert isinstance(pkg, EPackage)
        res.get_contents().add(pkg.e_factory_instance.create(save_model["Person"]))  # type: ignore[arg-type]
        assert "<xmi:XMI" not in res.save_to_string()

    def test_multiple_roots_wrapper(self, save_model: dict[str, object]) -> None:
        res = self._resource(save_model)
        pkg = save_model["pkg"]
        assert isinstance(pkg, EPackage)
        res.get_contents().add(pkg.e_factory_instance.create(save_model["Person"]))  # type: ignore[arg-type]
        res.get_contents().add(pkg.e_factory_instance.create(save_model["Person"]))  # type: ignore[arg-type]
        xml = res.save_to_string()
        assert "<xmi:XMI" in xml
        assert "</xmi:XMI>" in xml


# ── Load (.ecore) ─────────────────────────────────────────────────────


@pytest.fixture
def ecore_rs() -> BasicResourceSet:
    rs = BasicResourceSet()
    rs.get_package_registry().set(ECORE_NS_URI, get_ecore_package())
    return rs


def _load(rs: BasicResourceSet, xml: str, uri: str = "test://test.ecore") -> XMIResource:
    res = XMIResource(URI.create_uri(uri))
    res.set_resource_set(rs)
    res.load_from_string(xml)
    return res


class TestLoad:
    def test_simple_package(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="test" nsURI="http://test.example.com" nsPrefix="test">
</ecore:EPackage>"""
        res = _load(ecore_rs, xml)
        assert res.get_errors() == []
        assert res.get_contents().size() == 1
        pkg = res.get_contents().get(0)
        assert pkg.name == "test"  # type: ignore[attr-defined]
        assert pkg.ns_uri == "http://test.example.com"  # type: ignore[attr-defined]

    def test_package_with_eclass(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="test" nsURI="http://test.example.com" nsPrefix="test">
  <eClassifiers xsi:type="ecore:EClass" name="Person"/>
</ecore:EPackage>"""
        res = _load(ecore_rs, xml)
        assert res.get_errors() == []
        pkg = res.get_contents().get(0)
        assert pkg.e_classifiers.size() == 1  # type: ignore[attr-defined]
        assert pkg.e_classifiers.get(0).name == "Person"  # type: ignore[attr-defined]

    def test_eclass_with_eattribute(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="test" nsURI="http://test.example.com" nsPrefix="test">
  <eClassifiers xsi:type="ecore:EClass" name="Person">
    <eStructuralFeatures xsi:type="ecore:EAttribute" name="name" \
eType="ecore:EDataType http://www.eclipse.org/emf/2002/Ecore#//EString"/>
  </eClassifiers>
</ecore:EPackage>"""
        res = _load(ecore_rs, xml)
        assert res.get_errors() == []
        person = res.get_contents().get(0).e_classifiers.get(0)  # type: ignore[attr-defined]
        attr = person.e_structural_features.get(0)
        assert attr.name == "name"
        assert attr.e_type.name == "EString"

    def test_eannotations(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="test" nsURI="http://test.example.com" nsPrefix="test">
  <eClassifiers xsi:type="ecore:EClass" name="Person">
    <eAnnotations source="http://example.com/annotation">
      <details key="name" value="PersonClass"/>
      <details key="description" value="Represents a person"/>
    </eAnnotations>
  </eClassifiers>
</ecore:EPackage>"""
        res = _load(ecore_rs, xml)
        assert res.get_errors() == []
        person = res.get_contents().get(0).e_classifiers.get(0)  # type: ignore[attr-defined]
        assert len(person.e_annotations) == 1
        details = person.e_annotations[0].details
        assert details.size() == 2
        assert details.get_by_key("name") == "PersonClass"
        assert details.get_by_key("description") == "Represents a person"
        assert details.get(0).e_container() is person.e_annotations[0]

    def test_eenum_with_literals(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="test" nsURI="http://test.example.com" nsPrefix="test">
  <eClassifiers xsi:type="ecore:EEnum" name="Color">
    <eLiterals name="RED" value="0"/>
    <eLiterals name="GREEN" value="1"/>
    <eLiterals name="BLUE" value="2"/>
  </eClassifiers>
</ecore:EPackage>"""
        res = _load(ecore_rs, xml)
        assert res.get_errors() == []
        color = res.get_contents().get(0).e_classifiers.get(0)  # type: ignore[attr-defined]
        assert len(color.e_literals) == 3
        assert color.e_literals[1].name == "GREEN"
        assert color.e_literals[2].value == 2

    def test_internal_name_reference(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="query" nsURI="http://test.example.com/query" nsPrefix="query">
  <eClassifiers xsi:type="ecore:EClass" name="SortEntity">
    <eStructuralFeatures xsi:type="ecore:EAttribute" name="sortOrder" lowerBound="1" \
eType="#//SortOrder" defaultValueLiteral="DESC"/>
  </eClassifiers>
  <eClassifiers xsi:type="ecore:EEnum" name="SortOrder">
    <eLiterals name="DESC"/>
    <eLiterals name="ASC" value="1"/>
  </eClassifiers>
</ecore:EPackage>"""
        res = _load(ecore_rs, xml, "test://query.ecore")
        assert res.get_errors() == []
        pkg = res.get_contents().get(0)
        assert pkg.e_classifiers.size() == 2  # type: ignore[attr-defined]
        sort_entity = pkg.e_classifiers.get(0)  # type: ignore[attr-defined]
        attr = sort_entity.e_structural_features.get(0)
        assert attr.e_type is not None
        assert attr.e_type.name == "SortOrder"

    def test_resolve_name_fragments_directly(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="test" nsURI="http://test.example.com" nsPrefix="test">
  <eClassifiers xsi:type="ecore:EEnum" name="MyEnum"/>
  <eClassifiers xsi:type="ecore:EClass" name="MyClass"/>
</ecore:EPackage>"""
        res = _load(ecore_rs, xml)
        my_enum = res.get_e_object("//MyEnum")
        assert my_enum is not None and my_enum.name == "MyEnum"  # type: ignore[attr-defined]
        my_class = res.get_e_object("//MyClass")
        assert my_class is not None and my_class.name == "MyClass"  # type: ignore[attr-defined]
        assert res.get_e_object("//NonExistent") is None

    def test_subpackages(self, ecore_rs: BasicResourceSet) -> None:
        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ecore:EPackage {ECORE_HEADER} name="root" nsURI="http://example.com/root" nsPrefix="root">
  <eSubpackages name="subpkg1" nsURI="http://example.com/subpkg1" nsPrefix="subpkg1">
    <eClassifiers xsi:type="ecore:EClass" name="SubClass1"/>
  </eSubpackages>
</ecore:EPackage>"""
        res = _load(ecore_rs, xml, "test://root.ecore")
        assert res.get_errors() == []
        root = res.get_contents().get(0)
        assert root.e_subpackages.size() == 1  # type: ignore[attr-defined]
        ecore_rs.get_package_registry().set("http://example.com/root", root)  # type: ignore[arg-type]
        sub = ecore_rs.get_package_registry().get_e_package("http://example.com/subpkg1")
        assert sub is not None and sub.name == "subpkg1"


class TestRoundTrip:
    def test_save_then_load(self, save_model: dict[str, object]) -> None:
        pkg = save_model["pkg"]
        assert isinstance(pkg, EPackage)
        rs = save_model["rs"]
        assert isinstance(rs, BasicResourceSet)
        res = XMIResource(URI.create_uri("test://model.xmi"))
        res.set_resource_set(rs)
        person = pkg.e_factory_instance.create(save_model["Person"])  # type: ignore[arg-type]
        person.e_set(_f(save_model["Person"], "name"), "Alice")
        person.e_set(_f(save_model["Person"], "age"), 42)
        a = pkg.e_factory_instance.create(save_model["Address"])  # type: ignore[arg-type]
        a.e_set(_f(save_model["Address"], "city"), "Jena")
        person.e_get(_f(save_model["Person"], "addresses")).add(a)
        res.get_contents().add(person)
        xml = res.save_to_string()

        res2 = XMIResource(URI.create_uri("test://model.xmi"))
        res2.set_resource_set(rs)
        res2.load_from_string(xml)
        assert res2.get_errors() == []
        lp = res2.get_contents().get(0)
        assert lp.e_get(_f(save_model["Person"], "name")) == "Alice"
        assert lp.e_get(_f(save_model["Person"], "age")) == 42
        la = lp.e_get(_f(save_model["Person"], "addresses")).get(0)
        assert la.e_get(_f(save_model["Address"], "city")) == "Jena"
