"""The self-describing Ecore metamodel package.

Mirrors ``src/ecore/EcorePackage.ts``. Builds the ``http://www.eclipse.org/emf/2002/Ecore``
package whose classifiers describe the metamodel itself (EClass, EAttribute,
EReference, …) plus the Ecore data types. The package is a lazily-initialized
singleton; first access registers it in the global :class:`PackageRegistry`.

The XMLType package and the metamodel objects' fully reflective ``e_get`` (mapping
features onto the hand-written Python attributes) are deferred to the
serialization phases that need them.
"""

from __future__ import annotations

from typing import Any

from emf.ecore.annotation import EAnnotation
from emf.ecore.classifier import (
    EClass,
    EClassifier,
    EDataType,
    EEnum,
    EEnumLiteral,
)
from emf.ecore.eobject import EObject, register_metaclass
from emf.ecore.factory import EFactory
from emf.ecore.feature import EAttribute, EReference, EStructuralFeature
from emf.ecore.named_element import EModelElement, ENamedElement
from emf.ecore.operation import EOperation, EParameter
from emf.ecore.package import EPackage
from emf.registry.package_registry import PackageRegistry

ECORE_NS_URI = "http://www.eclipse.org/emf/2002/Ecore"
ECORE_NS_PREFIX = "ecore"
XML_TYPE_NS_URI = "http://www.eclipse.org/emf/2003/XMLType"

_DEFAULTS_BY_INSTANCE_CLASS: dict[str, Any] = {
    "boolean": False,
    "int": 0,
    "long": 0,
    "short": 0,
    "byte": 0,
    "double": 0.0,
    "float": 0.0,
}


class EcorePackage(EPackage):
    """The Ecore metamodel, built once via :meth:`initialize`."""

    def __init__(self) -> None:
        super().__init__("ecore", ns_uri=ECORE_NS_URI, ns_prefix=ECORE_NS_PREFIX)
        self._initialized = False

    # ----- construction ----------------------------------------------------

    def initialize(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        self._create_data_types()
        self._create_classes()
        self._create_attributes()
        self._create_references()
        self.e_factory_instance = EcoreFactory(self)

    def _data_type(self, name: str, instance_class_name: str) -> EDataType:
        dt = EDataType(
            name,
            instance_class_name=instance_class_name,
            default_value=_DEFAULTS_BY_INSTANCE_CLASS.get(instance_class_name),
        )
        self.e_classifiers.add(dt)
        return dt

    def _create_data_types(self) -> None:
        self.eboolean = self._data_type("EBoolean", "boolean")
        self.eint = self._data_type("EInt", "int")
        self.estring = self._data_type("EString", "java.lang.String")
        self.edouble = self._data_type("EDouble", "double")
        self.efloat = self._data_type("EFloat", "float")
        self.elong = self._data_type("ELong", "long")
        self.eshort = self._data_type("EShort", "short")
        self.ebyte = self._data_type("EByte", "byte")
        self.echar = self._data_type("EChar", "char")
        self.edate = self._data_type("EDate", "java.util.Date")
        self.ebiginteger = self._data_type("EBigInteger", "java.math.BigInteger")
        self.ebigdecimal = self._data_type("EBigDecimal", "java.math.BigDecimal")
        self.efeaturemapentry = self._data_type(
            "EFeatureMapEntry", "org.eclipse.emf.ecore.util.FeatureMap.Entry"
        )
        self.ejavaobject = self._data_type("EJavaObject", "java.lang.Object")
        self.ejavaclass = self._data_type("EJavaClass", "java.lang.Class")

        # Nullable object-wrapper data types (default value None).
        self.ebooleanobject = self._data_type("EBooleanObject", "java.lang.Boolean")
        self.eintegerobject = self._data_type("EIntegerObject", "java.lang.Integer")
        self.ebyteobject = self._data_type("EByteObject", "java.lang.Byte")
        self.eshortobject = self._data_type("EShortObject", "java.lang.Short")
        self.elongobject = self._data_type("ELongObject", "java.lang.Long")
        self.efloatobject = self._data_type("EFloatObject", "java.lang.Float")
        self.edoubleobject = self._data_type("EDoubleObject", "java.lang.Double")
        self.echaracterobject = self._data_type("ECharacterObject", "java.lang.Character")

    def _new_class(
        self, name: str, *, abstract: bool = False, supertypes: tuple[EClass, ...] = ()
    ) -> EClass:
        cls = EClass(name, abstract=abstract)
        for sup in supertypes:
            cls.e_super_types.append(sup)
        self.e_classifiers.add(cls)
        return cls

    def _create_classes(self) -> None:
        self.eobject_class = self._new_class("EObject")
        self.emodelelement_class = self._new_class(
            "EModelElement", abstract=True, supertypes=(self.eobject_class,)
        )
        self.enamedelement_class = self._new_class(
            "ENamedElement", abstract=True, supertypes=(self.emodelelement_class,)
        )
        self.etypedelement_class = self._new_class(
            "ETypedElement", abstract=True, supertypes=(self.enamedelement_class,)
        )
        self.eclassifier_class = self._new_class(
            "EClassifier", abstract=True, supertypes=(self.enamedelement_class,)
        )
        self.eclass_class = self._new_class("EClass", supertypes=(self.eclassifier_class,))
        self.edatatype_class = self._new_class(
            "EDataType", supertypes=(self.eclassifier_class,)
        )
        self.eenum_class = self._new_class("EEnum", supertypes=(self.edatatype_class,))
        self.eenumliteral_class = self._new_class(
            "EEnumLiteral", supertypes=(self.enamedelement_class,)
        )
        self.epackage_class = self._new_class(
            "EPackage", supertypes=(self.enamedelement_class,)
        )
        self.efactory_class = self._new_class(
            "EFactory", supertypes=(self.emodelelement_class,)
        )
        self.estructuralfeature_class = self._new_class(
            "EStructuralFeature", abstract=True, supertypes=(self.etypedelement_class,)
        )
        self.eattribute_class = self._new_class(
            "EAttribute", supertypes=(self.estructuralfeature_class,)
        )
        self.ereference_class = self._new_class(
            "EReference", supertypes=(self.estructuralfeature_class,)
        )
        self.eoperation_class = self._new_class(
            "EOperation", supertypes=(self.etypedelement_class,)
        )
        self.eparameter_class = self._new_class(
            "EParameter", supertypes=(self.etypedelement_class,)
        )
        self.eannotation_class = self._new_class(
            "EAnnotation", supertypes=(self.emodelelement_class,)
        )
        self.etypeparameter_class = self._new_class(
            "ETypeParameter", supertypes=(self.enamedelement_class,)
        )
        self.egenerictype_class = self._new_class(
            "EGenericType", supertypes=(self.eobject_class,)
        )
        self.estringtostringmapentry_class = self._new_class(
            "EStringToStringMapEntry", supertypes=(self.eobject_class,)
        )

    def _attr(
        self, owner: EClass, name: str, e_type: EDataType, default_literal: str | None = None
    ) -> EAttribute:
        attr = EAttribute(name, e_type)
        if default_literal is not None:
            attr.default_value_literal = default_literal
        owner.e_structural_features.add(attr)
        return attr

    def _create_attributes(self) -> None:
        self._attr(self.enamedelement_class, "name", self.estring)

        self._attr(self.etypedelement_class, "ordered", self.eboolean, "true")
        self._attr(self.etypedelement_class, "unique", self.eboolean, "true")
        self._attr(self.etypedelement_class, "lowerBound", self.eint, "0")
        self._attr(self.etypedelement_class, "upperBound", self.eint, "1")

        self._attr(self.eclassifier_class, "instanceClassName", self.estring)

        self._attr(self.eclass_class, "abstract", self.eboolean, "false")
        self._attr(self.eclass_class, "interface", self.eboolean, "false")

        self._attr(self.epackage_class, "nsURI", self.estring)
        self._attr(self.epackage_class, "nsPrefix", self.estring)

        self._attr(self.estructuralfeature_class, "changeable", self.eboolean, "true")
        self._attr(self.estructuralfeature_class, "volatile", self.eboolean, "false")
        self._attr(self.estructuralfeature_class, "transient", self.eboolean, "false")
        self._attr(self.estructuralfeature_class, "defaultValueLiteral", self.estring)
        self._attr(self.estructuralfeature_class, "unsettable", self.eboolean, "false")
        self._attr(self.estructuralfeature_class, "derived", self.eboolean, "false")

        self._attr(self.eattribute_class, "iD", self.eboolean, "false")

        self._attr(self.ereference_class, "containment", self.eboolean, "false")
        self._attr(self.ereference_class, "resolveProxies", self.eboolean, "true")

        self._attr(self.eenumliteral_class, "value", self.eint, "0")
        self._attr(self.eenumliteral_class, "literal", self.estring)

        self._attr(self.eannotation_class, "source", self.estring)

        self._attr(self.estringtostringmapentry_class, "key", self.estring)
        self._attr(self.estringtostringmapentry_class, "value", self.estring)

        self._attr(self.edatatype_class, "serializable", self.eboolean, "true")

    def _ref(
        self,
        owner: EClass,
        name: str,
        e_type: EClass,
        *,
        containment: bool = False,
        upper_bound: int = 1,
    ) -> EReference:
        ref = EReference(name, e_type)
        ref.containment = containment
        ref.upper_bound = upper_bound
        owner.e_structural_features.add(ref)
        return ref

    def _create_references(self) -> None:
        self._ref(
            self.emodelelement_class,
            "eAnnotations",
            self.eannotation_class,
            containment=True,
            upper_bound=-1,
        )
        self._ref(self.etypedelement_class, "eType", self.eclassifier_class)
        self._ref(self.eclass_class, "eSuperTypes", self.eclass_class, upper_bound=-1)
        self._ref(
            self.eclass_class,
            "eStructuralFeatures",
            self.estructuralfeature_class,
            containment=True,
            upper_bound=-1,
        )
        self._ref(
            self.eclass_class,
            "eOperations",
            self.eoperation_class,
            containment=True,
            upper_bound=-1,
        )
        self._ref(
            self.epackage_class,
            "eClassifiers",
            self.eclassifier_class,
            containment=True,
            upper_bound=-1,
        )
        self._ref(
            self.epackage_class,
            "eSubpackages",
            self.epackage_class,
            containment=True,
            upper_bound=-1,
        )
        self._ref(self.epackage_class, "eFactoryInstance", self.efactory_class)
        self._ref(
            self.eenum_class,
            "eLiterals",
            self.eenumliteral_class,
            containment=True,
            upper_bound=-1,
        )
        self._ref(self.ereference_class, "eOpposite", self.ereference_class)
        self._ref(
            self.eoperation_class,
            "eParameters",
            self.eparameter_class,
            containment=True,
            upper_bound=-1,
        )
        self._ref(
            self.eannotation_class,
            "details",
            self.estringtostringmapentry_class,
            containment=True,
            upper_bound=-1,
        )


class EcoreFactory(EFactory):
    """Factory that creates the concrete Python metamodel classes by name."""

    _BUILDERS: dict[str, type[EObject]] = {
        "EClass": EClass,
        "EAttribute": EAttribute,
        "EReference": EReference,
        "EDataType": EDataType,
        "EEnum": EEnum,
        "EEnumLiteral": EEnumLiteral,
        "EPackage": EPackage,
        "EOperation": EOperation,
        "EParameter": EParameter,
    }

    def create(self, e_class: EClass) -> EObject:
        if e_class.abstract or e_class.interface:
            raise ValueError(f"Cannot instantiate abstract/interface class {e_class.name}")
        builder = self._BUILDERS.get(e_class.name or "")
        if builder is not None:
            return builder()
        if e_class.name == "EAnnotation":
            from emf.ecore.annotation import EAnnotation

            return EAnnotation()
        return super().create(e_class)


_ecore_package: EcorePackage | None = None


def get_ecore_package() -> EcorePackage:
    """Return the Ecore metamodel singleton, initializing and registering it once."""
    global _ecore_package
    if _ecore_package is None:
        pkg = EcorePackage()
        pkg.initialize()
        _ecore_package = pkg
        PackageRegistry.INSTANCE.set(ECORE_NS_URI, pkg)
        _register_metaclasses(pkg)
    return _ecore_package


def _register_metaclasses(pkg: EcorePackage) -> None:
    """Wire each Python metamodel type to its Ecore literal for ``e_class()``."""
    register_metaclass(EObject, pkg.eobject_class)
    register_metaclass(EModelElement, pkg.emodelelement_class)
    register_metaclass(ENamedElement, pkg.enamedelement_class)
    register_metaclass(EClassifier, pkg.eclassifier_class)
    register_metaclass(EClass, pkg.eclass_class)
    register_metaclass(EDataType, pkg.edatatype_class)
    register_metaclass(EEnum, pkg.eenum_class)
    register_metaclass(EEnumLiteral, pkg.eenumliteral_class)
    register_metaclass(EPackage, pkg.epackage_class)
    register_metaclass(EFactory, pkg.efactory_class)
    register_metaclass(EStructuralFeature, pkg.estructuralfeature_class)
    register_metaclass(EAttribute, pkg.eattribute_class)
    register_metaclass(EReference, pkg.ereference_class)
    register_metaclass(EOperation, pkg.eoperation_class)
    register_metaclass(EParameter, pkg.eparameter_class)
    register_metaclass(EAnnotation, pkg.eannotation_class)
