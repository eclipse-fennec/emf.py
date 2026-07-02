"""Phase 2 — Ecore bootstrap, package registry, and EAnnotation.details EMap.

Validates the self-describing metamodel, URI resolution, the Ecore factory, and
the bootstrap-wired part of ``tests/EMap.test.ts`` (entries built from the real
``EStringToStringMapEntry`` class via ``EAnnotation.details``).
"""

from __future__ import annotations

from emf import (
    ECORE_NS_URI,
    EAnnotation,
    EAttribute,
    EClass,
    EObject,
    EReference,
    PackageRegistry,
    get_ecore_package,
)


class TestSingletonAndPackage:
    def test_singleton(self) -> None:
        assert get_ecore_package() is get_ecore_package()

    def test_package_metadata(self) -> None:
        pkg = get_ecore_package()
        assert pkg.name == "ecore"
        assert pkg.ns_uri == ECORE_NS_URI
        assert pkg.ns_prefix == "ecore"

    def test_registered_in_global_registry(self) -> None:
        pkg = get_ecore_package()
        assert PackageRegistry.INSTANCE.get_e_package(ECORE_NS_URI) is pkg
        assert ECORE_NS_URI in PackageRegistry.INSTANCE


class TestMetamodelStructure:
    def test_classifiers_resolvable_by_name(self) -> None:
        pkg = get_ecore_package()
        assert pkg.get_e_classifier("EClass") is pkg.eclass_class
        assert pkg.get_e_classifier("EAttribute") is pkg.eattribute_class
        assert pkg.get_e_classifier("EString") is pkg.estring

    def test_inheritance_chain(self) -> None:
        pkg = get_ecore_package()
        supers = pkg.eclass_class.e_all_super_types()
        assert pkg.eclassifier_class in supers
        assert pkg.enamedelement_class in supers
        assert pkg.emodelelement_class in supers
        assert pkg.eobject_class in supers

    def test_eclass_features(self) -> None:
        pkg = get_ecore_package()
        eclass = pkg.eclass_class
        abstract = eclass.get_e_structural_feature("abstract")
        assert isinstance(abstract, EAttribute)
        assert abstract.e_type is pkg.eboolean

        features = eclass.get_e_structural_feature("eStructuralFeatures")
        assert isinstance(features, EReference)
        assert features.containment is True
        assert features.many is True

        # inherited from ENamedElement
        assert eclass.get_e_structural_feature("name") is not None

    def test_ereference_eopposite_feature(self) -> None:
        pkg = get_ecore_package()
        opposite = pkg.ereference_class.get_e_structural_feature("eOpposite")
        assert isinstance(opposite, EReference)
        assert opposite.e_type is pkg.ereference_class

    def test_eannotation_features(self) -> None:
        pkg = get_ecore_package()
        assert pkg.eannotation_class.get_e_structural_feature("source") is not None
        details = pkg.eannotation_class.get_e_structural_feature("details")
        assert isinstance(details, EReference)
        assert details.containment is True

    def test_datatype_defaults(self) -> None:
        pkg = get_ecore_package()
        assert pkg.eint.default_value == 0
        assert pkg.eboolean.default_value is False
        assert pkg.estring.default_value is None


class TestEcoreFactory:
    def test_creates_metamodel_instances_by_name(self) -> None:
        pkg = get_ecore_package()
        factory = pkg.e_factory_instance
        assert isinstance(factory.create(pkg.eclass_class), EClass)
        assert isinstance(factory.create(pkg.eattribute_class), EAttribute)
        assert isinstance(factory.create(pkg.ereference_class), EReference)
        assert isinstance(factory.create(pkg.eannotation_class), EAnnotation)


class TestAnnotationDetailsEMap:
    def test_put_and_get_by_key(self) -> None:
        annotation = EAnnotation(source="http://example.com/doc")
        details = annotation.details
        assert details.put_by_key("name", "test") is None
        assert details.get_by_key("name") == "test"
        assert details.size() == 1

    def test_entry_is_contained_by_annotation(self) -> None:
        annotation = EAnnotation()
        annotation.details.put_by_key("k", "v")
        entry = annotation.details.get(0)
        assert isinstance(entry, EObject)
        assert entry.e_container() is annotation

    def test_remove_clears_container(self) -> None:
        annotation = EAnnotation()
        annotation.details.put_by_key("k", "v")
        entry = annotation.details.get(0)
        annotation.details.remove(entry)
        assert entry.e_container() is None
        assert annotation.details.contains_key("k") is False

    def test_to_map(self) -> None:
        annotation = EAnnotation()
        annotation.details.put_by_key("a", "1")
        annotation.details.put_by_key("b", "2")
        assert annotation.details.to_map() == {"a": "1", "b": "2"}
