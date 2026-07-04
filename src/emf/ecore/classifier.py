"""EClassifier, EClass, EDataType, EEnum, EEnumLiteral.

Mirrors ``src/EClassifier.ts``, ``EClass.ts``, ``EDataType.ts``, ``EEnum.ts``,
``EEnumLiteral.ts``. Feature/inheritance bookkeeping follows EMF: a class's full
feature list is its super types' features (ancestors first) followed by its own,
and a feature's id is its index in that list.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from emf.collections.elist import EList
from emf.ecore.feature import EAttribute, EReference, EStructuralFeature
from emf.ecore.named_element import ENamedElement

if TYPE_CHECKING:
    from emf.ecore.operation import EOperation
    from emf.ecore.package import EPackage


class EClassifier(ENamedElement):
    """Base for :class:`EClass` and :class:`EDataType`."""

    _OWN_E_FEATURES = {"instanceClassName": "instance_class_name"}

    def __init__(self, name: str | None = None) -> None:
        super().__init__(name)
        self._instance_class_name: str | None = None
        self._instance_class: type | None = None
        self._instance_type_name: str | None = None
        self._e_package: EPackage | None = None
        self._e_type_parameters: list[Any] = []

    @property
    def instance_class_name(self) -> str | None:
        return self._instance_class_name

    @instance_class_name.setter
    def instance_class_name(self, value: str | None) -> None:
        self._instance_class_name = value

    @property
    def instance_class(self) -> type | None:
        return self._instance_class

    @instance_class.setter
    def instance_class(self, value: type | None) -> None:
        self._instance_class = value

    @property
    def instance_type_name(self) -> str | None:
        return self._instance_type_name

    @instance_type_name.setter
    def instance_type_name(self, value: str | None) -> None:
        self._instance_type_name = value

    @property
    def e_package(self) -> EPackage | None:
        return self._e_package

    @property
    def e_type_parameters(self) -> list[Any]:
        return self._e_type_parameters

    @property
    def default_value(self) -> Any:
        return None

    @property
    def classifier_id(self) -> int:
        if self._e_package is None:
            return -1
        return self._e_package.e_classifiers.index_of(self)

    def is_instance(self, obj: Any) -> bool:
        raise NotImplementedError


class _StructuralFeaturesEList(EList[EStructuralFeature]):
    """The containment list backing ``EClass.e_structural_features``.

    Maintains the inverse ``feature.e_containing_class`` link.
    """

    def _did_add(self, index: int, element: EStructuralFeature) -> None:
        element._e_containing_class = self._owner  # type: ignore[assignment]
        super()._did_add(index, element)

    def _did_add_many(self, index: int, elements: list[EStructuralFeature]) -> None:
        for element in elements:
            element._e_containing_class = self._owner  # type: ignore[assignment]
        super()._did_add_many(index, elements)

    def _did_set(self, index: int, new_element: EStructuralFeature, old_element: EStructuralFeature) -> None:
        old_element._e_containing_class = None
        new_element._e_containing_class = self._owner  # type: ignore[assignment]
        super()._did_set(index, new_element, old_element)

    def _did_remove(self, index: int, element: EStructuralFeature) -> None:
        element._e_containing_class = None
        super()._did_remove(index, element)

    def _did_clear(self, old_data: list[EStructuralFeature]) -> None:
        for element in old_data:
            element._e_containing_class = None
        super()._did_clear(old_data)


class _OperationsEList(EList["EOperation"]):
    """The containment list backing ``EClass.e_operations``.

    Maintains the inverse ``operation.e_containing_class`` link.
    """

    def _did_add(self, index: int, element: EOperation) -> None:
        element._e_containing_class = self._owner  # type: ignore[assignment]
        super()._did_add(index, element)

    def _did_add_many(self, index: int, elements: list[EOperation]) -> None:
        for element in elements:
            element._e_containing_class = self._owner  # type: ignore[assignment]
        super()._did_add_many(index, elements)

    def _did_set(self, index: int, new_element: EOperation, old_element: EOperation) -> None:
        old_element._e_containing_class = None
        new_element._e_containing_class = self._owner  # type: ignore[assignment]
        super()._did_set(index, new_element, old_element)

    def _did_remove(self, index: int, element: EOperation) -> None:
        element._e_containing_class = None
        super()._did_remove(index, element)

    def _did_clear(self, old_data: list[EOperation]) -> None:
        for element in old_data:
            element._e_containing_class = None
        super()._did_clear(old_data)


class EClass(EClassifier):
    """A modeled class: features, operations, and multiple inheritance."""

    _OWN_E_FEATURES = {
        "abstract": "abstract",
        "interface": "interface",
        "eSuperTypes": "e_super_types",
        "eStructuralFeatures": "e_structural_features",
        "eOperations": "e_operations",
    }

    def __init__(self, name: str | None = None, *, abstract: bool = False) -> None:
        super().__init__(name)
        self._abstract = abstract
        self._interface = False
        self._e_super_types: list[EClass] = []
        self._e_structural_features: _StructuralFeaturesEList = _StructuralFeaturesEList(self)
        self._e_operations: _OperationsEList = _OperationsEList(self)

    @property
    def abstract(self) -> bool:
        return self._abstract

    @abstract.setter
    def abstract(self, value: bool) -> None:
        self._abstract = value

    @property
    def interface(self) -> bool:
        return self._interface

    @interface.setter
    def interface(self, value: bool) -> None:
        self._interface = value

    # ----- inheritance -----------------------------------------------------

    @property
    def e_super_types(self) -> list[EClass]:
        return self._e_super_types

    def e_all_super_types(self) -> list[EClass]:
        result: list[EClass] = []
        for sup in self._e_super_types:
            for ancestor in sup.e_all_super_types():
                if ancestor not in result:
                    result.append(ancestor)
            if sup not in result:
                result.append(sup)
        return result

    def is_super_type_of(self, some_class: EClass) -> bool:
        return some_class is self or self in some_class.e_all_super_types()

    # ----- features --------------------------------------------------------

    @property
    def e_structural_features(self) -> EList[EStructuralFeature]:
        return self._e_structural_features

    def e_all_structural_features(self) -> list[EStructuralFeature]:
        result: list[EStructuralFeature] = []
        for sup in self.e_all_super_types():
            result.extend(sup.e_structural_features)
        result.extend(self._e_structural_features)
        return result

    @property
    def e_attributes(self) -> list[EAttribute]:
        return [f for f in self._e_structural_features if isinstance(f, EAttribute)]

    def e_all_attributes(self) -> list[EAttribute]:
        return [f for f in self.e_all_structural_features() if isinstance(f, EAttribute)]

    @property
    def e_references(self) -> list[EReference]:
        return [f for f in self._e_structural_features if isinstance(f, EReference)]

    def e_all_references(self) -> list[EReference]:
        return [f for f in self.e_all_structural_features() if isinstance(f, EReference)]

    def e_all_containments(self) -> list[EReference]:
        return [r for r in self.e_all_references() if r.containment]

    @property
    def e_id_attribute(self) -> EAttribute | None:
        for attr in self.e_all_attributes():
            if attr.id:
                return attr
        return None

    def get_e_structural_feature(
        self, name_or_id: str | int
    ) -> EStructuralFeature | None:
        features = self.e_all_structural_features()
        if isinstance(name_or_id, int):
            if 0 <= name_or_id < len(features):
                return features[name_or_id]
            return None
        for feature in features:
            if feature.name == name_or_id:
                return feature
        return None

    @property
    def feature_count(self) -> int:
        return len(self.e_all_structural_features())

    def get_feature_id(self, feature: EStructuralFeature) -> int:
        features = self.e_all_structural_features()
        try:
            return features.index(feature)
        except ValueError:
            return -1

    # ----- operations ------------------------------------------------------

    @property
    def e_operations(self) -> EList[EOperation]:
        return self._e_operations

    def e_all_operations(self) -> list[EOperation]:
        result: list[EOperation] = []
        for sup in self.e_all_super_types():
            result.extend(sup.e_operations)
        result.extend(self._e_operations)
        return result

    def get_e_operation(self, name: str) -> EOperation | None:
        for op in self.e_all_operations():
            if op.name == name:
                return op
        return None

    # ----- classifier ------------------------------------------------------

    @property
    def default_value(self) -> Any:
        return None

    def is_instance(self, obj: Any) -> bool:
        from emf.ecore.eobject import EObject

        if not isinstance(obj, EObject):
            return False
        obj_class = obj.e_class()
        if obj_class is None:
            return False
        return self.is_super_type_of(obj_class)

    def e_contents(self) -> list[Any]:
        # Containment navigation over known attributes (not yet fully reflective).
        contents: list[Any] = list(self._e_structural_features)
        contents.extend(self._e_operations)
        return contents


class EDataType(EClassifier):
    """A data type (primitives, strings, dates, …)."""

    _OWN_E_FEATURES = {"serializable": "serializable"}

    def __init__(
        self,
        name: str | None = None,
        *,
        instance_class_name: str | None = None,
        default_value: Any = None,
    ) -> None:
        super().__init__(name)
        self._instance_class_name = instance_class_name
        self._serializable = True
        self._default_value = default_value

    @property
    def serializable(self) -> bool:
        return self._serializable

    @serializable.setter
    def serializable(self, value: bool) -> None:
        self._serializable = value

    @property
    def default_value(self) -> Any:
        return self._default_value

    @default_value.setter
    def default_value(self, value: Any) -> None:
        self._default_value = value

    def is_instance(self, obj: Any) -> bool:
        instance_class = self._instance_class
        if instance_class is not None:
            return isinstance(obj, instance_class)
        return True


class EEnumLiteral(ENamedElement):
    """A single literal of an :class:`EEnum`."""

    _OWN_E_FEATURES = {"value": "value", "literal": "literal"}

    def __init__(
        self, name: str | None = None, value: int = 0, literal: str | None = None
    ) -> None:
        super().__init__(name)
        self._value = value
        self._instance: Any = None
        self._literal = literal if literal is not None else name
        self._e_enum: EEnum | None = None

    @property
    def value(self) -> int:
        return self._value

    @value.setter
    def value(self, value: int) -> None:
        self._value = value

    @property
    def instance(self) -> Any:
        return self._instance

    @instance.setter
    def instance(self, value: Any) -> None:
        self._instance = value

    @property
    def literal(self) -> str | None:
        return self._literal

    @literal.setter
    def literal(self, value: str | None) -> None:
        self._literal = value

    @property
    def e_enum(self) -> EEnum | None:
        return self._e_enum


class EEnum(EDataType):
    """An enumeration data type."""

    _OWN_E_FEATURES = {"eLiterals": "e_literals"}

    def __init__(self, name: str | None = None) -> None:
        super().__init__(name)
        self._e_literals: list[EEnumLiteral] = []

    @property
    def e_literals(self) -> list[EEnumLiteral]:
        return self._e_literals

    def add_literal(self, literal: EEnumLiteral) -> None:
        literal._e_enum = self
        self._e_literals.append(literal)

    def get_e_enum_literal(self, key: str | int) -> EEnumLiteral | None:
        if isinstance(key, int):
            for lit in self._e_literals:
                if lit.value == key:
                    return lit
            return None
        for lit in self._e_literals:
            if lit.name == key:
                return lit
        return None

    def get_e_enum_literal_by_literal(self, literal: str) -> EEnumLiteral | None:
        for lit in self._e_literals:
            if lit.literal == literal:
                return lit
        return None

    @property
    def default_value(self) -> Any:
        if self._default_value is not None:
            return self._default_value
        if self._e_literals:
            first = self._e_literals[0]
            return first.instance if first.instance is not None else first
        return None

    @default_value.setter
    def default_value(self, value: Any) -> None:
        self._default_value = value
