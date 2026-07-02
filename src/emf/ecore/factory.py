"""EFactory — creates instances of EClasses and (de)serializes data values.

Mirrors ``src/EFactory.ts`` / ``runtime/BasicEFactory.ts``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from emf.ecore.classifier import EClass, EDataType, EEnum
from emf.ecore.eobject import DynamicEObject, EObject
from emf.ecore.named_element import EModelElement

if TYPE_CHECKING:
    from emf.ecore.package import EPackage

#: A creator builds a model object for a given EClass.
Creator = Callable[[EClass], EObject]


class EFactory(EModelElement):
    """Creates class instances and converts data-type values to/from strings."""

    def __init__(self, e_package: EPackage | None = None) -> None:
        super().__init__()
        self._e_package = e_package
        self._creators: dict[EClass, Creator] = {}

    @property
    def e_package(self) -> EPackage | None:
        return self._e_package

    @e_package.setter
    def e_package(self, value: EPackage | None) -> None:
        self._e_package = value

    def register_creator(self, e_class: EClass, creator: Creator) -> None:
        """Register a custom creator for a specific EClass (optional)."""
        self._creators[e_class] = creator

    def create(self, e_class: EClass) -> EObject:
        """Create a new instance of ``e_class``."""
        if e_class.abstract or e_class.interface:
            raise ValueError(f"Cannot instantiate abstract/interface class {e_class.name}")
        creator = self._creators.get(e_class)
        if creator is not None:
            return creator(e_class)
        return DynamicEObject(e_class)

    def create_from_string(self, e_data_type: EDataType, literal_value: str) -> Any:
        """Parse ``literal_value`` into a value of ``e_data_type``."""
        if isinstance(e_data_type, EEnum):
            lit = e_data_type.get_e_enum_literal(literal_value)
            if lit is None:
                lit = e_data_type.get_e_enum_literal_by_literal(literal_value)
            return lit.instance if lit is not None and lit.instance is not None else lit

        instance_class_name = e_data_type.instance_class_name
        if instance_class_name in ("int", "long", "short", "byte", "java.lang.Integer"):
            return int(literal_value)
        if instance_class_name in ("float", "double", "java.lang.Double"):
            return float(literal_value)
        if instance_class_name in ("boolean", "java.lang.Boolean"):
            return literal_value.strip().lower() == "true"
        return literal_value

    def convert_to_string(self, e_data_type: EDataType, instance_value: Any) -> str:
        """Render ``instance_value`` of ``e_data_type`` to its literal form."""
        if instance_value is None:
            return ""
        if isinstance(e_data_type, EEnum):
            from emf.ecore.classifier import EEnumLiteral

            if isinstance(instance_value, EEnumLiteral):
                return instance_value.literal or instance_value.name or ""
            lit = e_data_type.get_e_enum_literal(instance_value)
            if lit is not None:
                return lit.literal or lit.name or ""
        if isinstance(instance_value, bool):
            return "true" if instance_value else "false"
        return str(instance_value)
