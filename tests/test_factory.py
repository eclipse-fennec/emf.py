"""Port of ``tests/Factory.test.ts`` — EFactory + EcoreDataTypes conformance."""

from __future__ import annotations

import pytest

from emf import EClass, EcoreDataTypes, EFactory, EPackage


@pytest.fixture
def test_factory() -> EFactory:
    test_class = EClass("TestClass")
    pkg = EPackage("test", ns_uri="http://example.com/test", ns_prefix="test")
    pkg.e_classifiers.add(test_class)
    factory = pkg.e_factory_instance
    factory._test_class = test_class  # type: ignore[attr-defined]
    factory._test_package = pkg  # type: ignore[attr-defined]
    return factory


class TestCreate:
    def test_creates_instances_of_eclass(self, test_factory: EFactory) -> None:
        test_class = test_factory._test_class  # type: ignore[attr-defined]
        instance = test_factory.create(test_class)
        assert instance is not None
        assert instance.e_class() is test_class

    def test_creates_multiple_distinct_instances(self, test_factory: EFactory) -> None:
        test_class = test_factory._test_class  # type: ignore[attr-defined]
        i1 = test_factory.create(test_class)
        i2 = test_factory.create(test_class)
        assert i1 is not i2
        assert i1.e_class() is test_class
        assert i2.e_class() is test_class

    def test_throws_for_abstract_classes(self, test_factory: EFactory) -> None:
        test_class = test_factory._test_class  # type: ignore[attr-defined]
        test_class.abstract = True
        with pytest.raises(ValueError):
            test_factory.create(test_class)

    def test_throws_for_interfaces(self, test_factory: EFactory) -> None:
        test_class = test_factory._test_class  # type: ignore[attr-defined]
        test_class.interface = True
        with pytest.raises(ValueError):
            test_factory.create(test_class)


class TestCreateFromString:
    def test_string_to_boolean(self, test_factory: EFactory) -> None:
        assert test_factory.create_from_string(EcoreDataTypes.EBoolean, "true") is True
        assert test_factory.create_from_string(EcoreDataTypes.EBoolean, "false") is False

    def test_string_to_int(self, test_factory: EFactory) -> None:
        assert test_factory.create_from_string(EcoreDataTypes.EInt, "42") == 42

    def test_string_to_float(self, test_factory: EFactory) -> None:
        assert test_factory.create_from_string(EcoreDataTypes.EFloat, "3.14") == 3.14

    def test_string_to_double(self, test_factory: EFactory) -> None:
        assert test_factory.create_from_string(EcoreDataTypes.EDouble, "3.14159") == 3.14159

    def test_handles_string_type(self, test_factory: EFactory) -> None:
        assert test_factory.create_from_string(EcoreDataTypes.EString, "hello") == "hello"


class TestConvertToString:
    def test_boolean_to_string(self, test_factory: EFactory) -> None:
        assert test_factory.convert_to_string(EcoreDataTypes.EBoolean, True) == "true"

    def test_number_to_string(self, test_factory: EFactory) -> None:
        assert test_factory.convert_to_string(EcoreDataTypes.EInt, 42) == "42"

    def test_handles_none_values(self, test_factory: EFactory) -> None:
        assert test_factory.convert_to_string(EcoreDataTypes.EString, None) == ""


class TestRegisterCreator:
    def test_uses_custom_creator_when_registered(self, test_factory: EFactory) -> None:
        test_class = test_factory._test_class  # type: ignore[attr-defined]
        custom_instance = test_factory.create(test_class)
        called = {"flag": False}

        def creator(_: EClass) -> object:
            called["flag"] = True
            return custom_instance

        test_factory.register_creator(test_class, creator)
        result = test_factory.create(test_class)
        assert called["flag"] is True
        assert result is custom_instance


class TestGetEPackage:
    def test_returns_associated_package(self, test_factory: EFactory) -> None:
        assert test_factory.e_package is test_factory._test_package  # type: ignore[attr-defined]


class TestEcoreDataTypes:
    def test_estring(self) -> None:
        assert EcoreDataTypes.EString.name == "EString"
        assert EcoreDataTypes.EString.instance_class_name == "java.lang.String"

    def test_eint(self) -> None:
        assert EcoreDataTypes.EInt.name == "EInt"
        assert EcoreDataTypes.EInt.instance_class_name == "int"

    def test_eboolean(self) -> None:
        assert EcoreDataTypes.EBoolean.name == "EBoolean"
        assert EcoreDataTypes.EBoolean.instance_class_name == "boolean"

    def test_efloat(self) -> None:
        assert EcoreDataTypes.EFloat.name == "EFloat"
        assert EcoreDataTypes.EFloat.instance_class_name == "float"

    def test_edouble(self) -> None:
        assert EcoreDataTypes.EDouble.name == "EDouble"
        assert EcoreDataTypes.EDouble.instance_class_name == "double"

    def test_elong(self) -> None:
        assert EcoreDataTypes.ELong.name == "ELong"
        assert EcoreDataTypes.ELong.instance_class_name == "long"

    def test_correct_default_values(self) -> None:
        assert EcoreDataTypes.EBoolean.default_value is False
        assert EcoreDataTypes.EInt.default_value == 0
        assert EcoreDataTypes.EFloat.default_value == 0.0
        assert EcoreDataTypes.EString.default_value is None
