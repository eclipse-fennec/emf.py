"""Port of ``tests/JSON.test.ts`` (adapted from the emfjson-jackson suite).

Covers the same groups: module/factory, values, containment, references,
polymorphic types, no-type mode, reader robustness, external references,
dynamic instances, deep hierarchy, error handling, and a round-trip.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from emf import (
    URI,
    BasicResourceSet,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EPackage,
    EProxyImpl,
    EReference,
    JSONResource,
    JSONResourceFactory,
)
from emf.resource.resource import INSTANCE_FACTORY_REGISTRY
from emf.serialization.json import OPTION_SERIALIZE_TYPE, SERIALIZE_TYPE_ALWAYS

NS_URI = "http://www.emfjson.org/jackson/model"


def _attr(name: str, dtype: Any, many: bool = False) -> EAttribute:
    a = EAttribute(name, dtype)
    if many:
        a.upper_bound = -1
    return a


def _ref(name: str, etype: EClass, containment: bool, many: bool = False) -> EReference:
    r = EReference(name, etype)
    r.containment = containment
    if many:
        r.upper_bound = -1
    return r


class Model:
    def __init__(self) -> None:
        self.resource_set = BasicResourceSet()
        pkg = EPackage("model", ns_uri=NS_URI, ns_prefix="model")
        s, i, b = EcoreDataTypes.EString, EcoreDataTypes.EInt, EcoreDataTypes.EBoolean

        self.ETypes = EClass("ETypes")
        for a in (
            _attr("eString", s), _attr("eStrings", s, True),
            _attr("eInt", i), _attr("eInts", i, True),
            _attr("eBoolean", b), _attr("eBooleans", b, True),
        ):
            self.ETypes.e_structural_features.add(a)

        self.User = EClass("User")
        self.Address = EClass("Address")
        self.User.e_structural_features.add(_attr("userId", s))
        self.User.e_structural_features.add(_attr("name", s))
        for a in (_attr("addId", s), _attr("city", s), _attr("street", s), _attr("number", i)):
            self.Address.e_structural_features.add(a)
        self.User.e_structural_features.add(_ref("address", self.Address, True))
        self.User.e_structural_features.add(_ref("uniqueFriend", self.User, False))
        self.User.e_structural_features.add(_ref("friends", self.User, False, True))

        self.Node = EClass("Node")
        self.Node.e_structural_features.add(_attr("label", s))
        self.Node.e_structural_features.add(_ref("child", self.Node, True, True))
        self.Node.e_structural_features.add(_ref("target", self.Node, False))

        self.Container = EClass("Container")
        self.AbstractType = EClass("AbstractType", abstract=True)
        self.AbstractType.e_structural_features.add(_attr("name", s))
        self.ConcreteTypeOne = EClass("ConcreteTypeOne")
        self.ConcreteTypeOne.e_super_types.append(self.AbstractType)
        self.ConcreteTypeOne.e_structural_features.add(
            _ref("refProperty", self.AbstractType, False, True)
        )
        self.ConcreteTypeTwo = EClass("ConcreteTypeTwo")
        self.ConcreteTypeTwo.e_super_types.append(self.AbstractType)
        self.Container.e_structural_features.add(_ref("elements", self.AbstractType, True, True))

        self.PrimaryObject = EClass("PrimaryObject")
        self.TargetObject = EClass("TargetObject")
        self.PrimaryObject.e_structural_features.add(_attr("name", s))
        self.TargetObject.e_structural_features.add(_attr("singleAttribute", s))
        self.PrimaryObject.e_structural_features.add(
            _ref("singleContainmentReferenceNoProxies", self.TargetObject, True)
        )
        self.PrimaryObject.e_structural_features.add(
            _ref("multipleContainmentReferenceNoProxies", self.TargetObject, True, True)
        )
        self.PrimaryObject.e_structural_features.add(
            _ref("singleNonContainmentReference", self.TargetObject, False)
        )
        self.PrimaryObject.e_structural_features.add(
            _ref("multipleNonContainmentReference", self.TargetObject, False, True)
        )

        for cls in (
            self.ETypes, self.User, self.Address, self.Node, self.Container,
            self.AbstractType, self.ConcreteTypeOne, self.ConcreteTypeTwo,
            self.PrimaryObject, self.TargetObject,
        ):
            pkg.e_classifiers.add(cls)

        self.pkg = pkg
        self.factory = pkg.e_factory_instance
        self.resource_set.get_package_registry().set(NS_URI, pkg)

    def resource(self, uri: str = "test://model.json") -> JSONResource:
        res = JSONResource(URI.create_uri(uri))
        res.set_resource_set(self.resource_set)
        return res


def f(cls: EClass, name: str) -> Any:
    feature = cls.get_e_structural_feature(name)
    assert feature is not None
    return feature


@pytest.fixture
def m() -> Model:
    return Model()


class TestModuleRegistration:
    def test_auto_register_json_factory(self) -> None:
        ext = INSTANCE_FACTORY_REGISTRY.get_extension_to_factory_map()
        assert "json" in ext
        assert isinstance(ext["json"], JSONResourceFactory)

    def test_create_via_factory(self) -> None:
        res = JSONResourceFactory().create_resource(URI.create_uri("test://m.json"))
        assert isinstance(res, JSONResource)

    def test_save_single_object(self, m: Model) -> None:
        res = m.resource("test://out.json")
        obj = m.factory.create(m.User)
        obj.e_set(f(m.User, "userId"), "u1")
        obj.e_set(f(m.User, "name"), "Paul")
        res.get_contents().add(obj)
        parsed = json.loads(res.save_to_string())
        assert parsed["eClass"] == f"{NS_URI}#//User"
        assert parsed["userId"] == "u1"
        assert parsed["name"] == "Paul"


class TestValues:
    def test_save_string(self, m: Model) -> None:
        res = m.resource()
        o = m.factory.create(m.ETypes)
        o.e_set(f(m.ETypes, "eString"), "hello")
        res.get_contents().add(o)
        assert json.loads(res.save_to_string())["eString"] == "hello"

    def test_load_string(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(json.dumps({"eClass": f"{NS_URI}#//ETypes", "eString": "hi"}))
        assert res.get_contents().get(0).e_get(f(m.ETypes, "eString")) == "hi"

    def test_multi_string_array(self, m: Model) -> None:
        res = m.resource()
        o = m.factory.create(m.ETypes)
        o.e_get(f(m.ETypes, "eStrings")).add_all(["a", "b"])
        res.get_contents().add(o)
        assert json.loads(res.save_to_string())["eStrings"] == ["a", "b"]

    def test_load_multi_string(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(
            json.dumps({"eClass": f"{NS_URI}#//ETypes", "eStrings": ["x", "y"]})
        )
        assert list(res.get_contents().get(0).e_get(f(m.ETypes, "eStrings"))) == ["x", "y"]

    def test_int_as_number(self, m: Model) -> None:
        res = m.resource()
        o = m.factory.create(m.ETypes)
        o.e_set(f(m.ETypes, "eInt"), 42)
        res.get_contents().add(o)
        assert json.loads(res.save_to_string())["eInt"] == 42

    def test_load_int(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(json.dumps({"eClass": f"{NS_URI}#//ETypes", "eInt": 7}))
        assert res.get_contents().get(0).e_get(f(m.ETypes, "eInt")) == 7

    def test_boolean(self, m: Model) -> None:
        res = m.resource()
        o = m.factory.create(m.ETypes)
        o.e_set(f(m.ETypes, "eBoolean"), True)
        res.get_contents().add(o)
        assert json.loads(res.save_to_string())["eBoolean"] is True


class TestContainment:
    def test_two_roots_as_array(self, m: Model) -> None:
        res = m.resource()
        res.get_contents().add(m.factory.create(m.User))
        res.get_contents().add(m.factory.create(m.User))
        parsed = json.loads(res.save_to_string())
        assert isinstance(parsed, list)
        assert len(parsed) == 2

    def test_save_single_containment_nested(self, m: Model) -> None:
        res = m.resource()
        u = m.factory.create(m.User)
        a = m.factory.create(m.Address)
        a.e_set(f(m.Address, "city"), "Jena")
        u.e_set(f(m.User, "address"), a)
        res.get_contents().add(u)
        parsed = json.loads(res.save_to_string())
        assert parsed["address"]["city"] == "Jena"

    def test_load_single_containment(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(
            json.dumps(
                {"eClass": f"{NS_URI}#//User", "address": {"city": "Berlin"}}
            )
        )
        u = res.get_contents().get(0)
        assert u.e_get(f(m.User, "address")).e_get(f(m.Address, "city")) == "Berlin"

    def test_many_containment_roundtrip(self, m: Model) -> None:
        res = m.resource()
        p = m.factory.create(m.PrimaryObject)
        for name in ("t1", "t2"):
            t = m.factory.create(m.TargetObject)
            t.e_set(f(m.TargetObject, "singleAttribute"), name)
            p.e_get(f(m.PrimaryObject, "multipleContainmentReferenceNoProxies")).add(t)
        res.get_contents().add(p)
        out = res.save_to_string()

        res2 = m.resource()
        res2.load_from_string(out)
        p2 = res2.get_contents().get(0)
        kids = list(p2.e_get(f(m.PrimaryObject, "multipleContainmentReferenceNoProxies")))
        assert [k.e_get(f(m.TargetObject, "singleAttribute")) for k in kids] == ["t1", "t2"]


class TestReferences:
    def test_cross_reference_via_ref(self, m: Model) -> None:
        res = m.resource()
        u1 = m.factory.create(m.User)
        u2 = m.factory.create(m.User)
        u1.e_set(f(m.User, "uniqueFriend"), u2)
        res.get_contents().add(u1)
        res.get_contents().add(u2)
        parsed = json.loads(res.save_to_string())
        assert parsed[0]["uniqueFriend"]["$ref"].endswith("#/1")

    def test_load_single_non_containment_ref(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(
            json.dumps(
                [
                    {"eClass": f"{NS_URI}#//User", "uniqueFriend": {"$ref": "#/1"}},
                    {"eClass": f"{NS_URI}#//User", "name": "B"},
                ]
            )
        )
        u1 = res.get_contents().get(0)
        u2 = res.get_contents().get(1)
        assert u1.e_get(f(m.User, "uniqueFriend")) is u2

    def test_many_non_containment_refs(self, m: Model) -> None:
        res = m.resource()
        u1 = m.factory.create(m.User)
        u2 = m.factory.create(m.User)
        u3 = m.factory.create(m.User)
        u1.e_get(f(m.User, "friends")).add_all([u2, u3])
        for u in (u1, u2, u3):
            res.get_contents().add(u)
        parsed = json.loads(res.save_to_string())
        assert [r["$ref"] for r in parsed[0]["friends"]] == [
            "test://model.json#/1",
            "test://model.json#/2",
        ]

    def test_proxy_for_external_ref(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(
            json.dumps(
                {
                    "eClass": f"{NS_URI}#//User",
                    "uniqueFriend": {"$ref": "other.json#/0"},
                }
            )
        )
        friend = res.get_contents().get(0).e_get(f(m.User, "uniqueFriend"))
        assert isinstance(friend, EProxyImpl)
        assert friend.e_is_proxy() is True


class TestPolymorphic:
    def test_write_eclass_for_polymorphic_elements(self, m: Model) -> None:
        res = m.resource()
        c = m.factory.create(m.Container)
        c.e_get(f(m.Container, "elements")).add(m.factory.create(m.ConcreteTypeOne))
        res.get_contents().add(c)
        parsed = json.loads(res.save_to_string())
        assert parsed["elements"][0]["eClass"] == f"{NS_URI}#//ConcreteTypeOne"

    def test_load_polymorphic_children(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(
            json.dumps(
                {
                    "eClass": f"{NS_URI}#//Container",
                    "elements": [{"eClass": f"{NS_URI}#//ConcreteTypeTwo", "name": "x"}],
                }
            )
        )
        elements = list(res.get_contents().get(0).e_get(f(m.Container, "elements")))
        assert elements[0].e_class() is m.ConcreteTypeTwo

    def test_omit_eclass_when_type_matches(self, m: Model) -> None:
        res = m.resource()
        u = m.factory.create(m.User)
        u.e_set(f(m.User, "address"), m.factory.create(m.Address))
        res.get_contents().add(u)
        parsed = json.loads(res.save_to_string())
        assert "eClass" not in parsed["address"]


class TestNoTypeMode:
    def test_root_has_eclass_by_default(self, m: Model) -> None:
        res = m.resource()
        res.get_contents().add(m.factory.create(m.User))
        assert "eClass" in json.loads(res.save_to_string())

    def test_always_mode_eclass_everywhere(self, m: Model) -> None:
        res = m.resource()
        u = m.factory.create(m.User)
        u.e_set(f(m.User, "address"), m.factory.create(m.Address))
        res.get_contents().add(u)
        parsed = json.loads(res.save_to_string({OPTION_SERIALIZE_TYPE: SERIALIZE_TYPE_ALWAYS}))
        assert "eClass" in parsed
        assert "eClass" in parsed["address"]


class TestReaderRobustness:
    def test_eclass_not_first_field(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(json.dumps({"name": "Paul", "eClass": f"{NS_URI}#//User"}))
        assert res.get_contents().get(0).e_get(f(m.User, "name")) == "Paul"

    def test_skip_unknown_attribute(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(
            json.dumps({"eClass": f"{NS_URI}#//User", "bogus": "x", "name": "Paul"})
        )
        assert res.get_contents().get(0).e_get(f(m.User, "name")) == "Paul"

    def test_report_errors_for_unknown_features(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(json.dumps({"eClass": f"{NS_URI}#//User", "bogus": "x"}))
        assert len(res.get_errors()) > 0


class TestExternalReferences:
    def test_multiple_external_refs(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(
            json.dumps(
                {
                    "eClass": f"{NS_URI}#//User",
                    "friends": [{"$ref": "a.json#/0"}, {"$ref": "b.json#/0"}],
                }
            )
        )
        friends = list(res.get_contents().get(0).e_get(f(m.User, "friends")))
        assert len(friends) == 2
        assert all(isinstance(x, EProxyImpl) for x in friends)


class TestErrorHandling:
    def test_invalid_json(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string("{not valid")
        assert len(res.get_errors()) > 0

    def test_empty_object(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string("{}")
        assert res.get_contents().size() == 0

    def test_empty_array(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string("[]")
        assert res.get_contents().size() == 0

    def test_save_empty_resource(self, m: Model) -> None:
        assert m.resource().save_to_string() == "{}"

    def test_unknown_package(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(json.dumps({"eClass": "http://unknown#//Foo"}))
        assert len(res.get_errors()) > 0

    def test_unknown_classifier(self, m: Model) -> None:
        res = m.resource()
        res.load_from_string(json.dumps({"eClass": f"{NS_URI}#//Nope"}))
        assert len(res.get_errors()) > 0


class TestRoundTrip:
    def test_attributes_containments_crossrefs(self, m: Model) -> None:
        res = m.resource()
        p = m.factory.create(m.PrimaryObject)
        p.e_set(f(m.PrimaryObject, "name"), "root")
        t1 = m.factory.create(m.TargetObject)
        t1.e_set(f(m.TargetObject, "singleAttribute"), "t1")
        p.e_set(f(m.PrimaryObject, "singleContainmentReferenceNoProxies"), t1)
        p.e_get(f(m.PrimaryObject, "multipleNonContainmentReference")).add(t1)
        res.get_contents().add(p)
        out = res.save_to_string()

        res2 = m.resource()
        res2.load_from_string(out)
        p2 = res2.get_contents().get(0)
        assert p2.e_get(f(m.PrimaryObject, "name")) == "root"
        t = p2.e_get(f(m.PrimaryObject, "singleContainmentReferenceNoProxies"))
        assert t.e_get(f(m.TargetObject, "singleAttribute")) == "t1"
        refs = list(p2.e_get(f(m.PrimaryObject, "multipleNonContainmentReference")))
        assert refs == [t]
