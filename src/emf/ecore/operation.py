"""EOperation and EParameter.

Mirrors ``src/EOperation.ts`` and ``src/EParameter.ts``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from emf.collections.elist import EList
from emf.ecore.named_element import ENamedElement

if TYPE_CHECKING:
    from emf.ecore.classifier import EClass, EClassifier


class EParameter(ENamedElement):
    """A parameter of an :class:`EOperation`."""

    _OWN_E_FEATURES = {
        "eType": "e_type",
        "lowerBound": "lower_bound",
        "upperBound": "upper_bound",
    }

    def __init__(self, name: str | None = None, e_type: EClassifier | None = None) -> None:
        super().__init__(name)
        self._e_type = e_type
        self._lower_bound = 0
        self._upper_bound = 1
        self._e_operation: EOperation | None = None

    @property
    def e_type(self) -> EClassifier | None:
        return self._e_type

    @e_type.setter
    def e_type(self, value: EClassifier | None) -> None:
        self._e_type = value

    @property
    def e_operation(self) -> EOperation | None:
        return self._e_operation

    @property
    def lower_bound(self) -> int:
        return self._lower_bound

    @lower_bound.setter
    def lower_bound(self, value: int) -> None:
        self._lower_bound = value

    @property
    def upper_bound(self) -> int:
        return self._upper_bound

    @upper_bound.setter
    def upper_bound(self, value: int) -> None:
        self._upper_bound = value

    @property
    def many(self) -> bool:
        return self._upper_bound > 1 or self._upper_bound == -1

    @property
    def required(self) -> bool:
        return self._lower_bound >= 1


class EOperation(ENamedElement):
    """An operation of an :class:`EClass`."""

    _OWN_E_FEATURES = {
        "eType": "e_type",
        "lowerBound": "lower_bound",
        "upperBound": "upper_bound",
        "eParameters": "e_parameters",
        "eExceptions": "e_exceptions",
    }

    def __init__(self, name: str | None = None, e_type: EClassifier | None = None) -> None:
        super().__init__(name)
        self._e_type = e_type
        self._lower_bound = 0
        self._upper_bound = 1
        self._e_containing_class: EClass | None = None
        self._e_parameters: EList[EParameter] = EList(self)
        self._e_exceptions: list[EClassifier] = []

    @property
    def e_containing_class(self) -> EClass | None:
        return self._e_containing_class

    @property
    def e_type(self) -> EClassifier | None:
        return self._e_type

    @e_type.setter
    def e_type(self, value: EClassifier | None) -> None:
        self._e_type = value

    @property
    def e_parameters(self) -> EList[EParameter]:
        return self._e_parameters

    @property
    def e_exceptions(self) -> list[EClassifier]:
        return self._e_exceptions

    @property
    def lower_bound(self) -> int:
        return self._lower_bound

    @lower_bound.setter
    def lower_bound(self, value: int) -> None:
        self._lower_bound = value

    @property
    def upper_bound(self) -> int:
        return self._upper_bound

    @upper_bound.setter
    def upper_bound(self, value: int) -> None:
        self._upper_bound = value

    @property
    def many(self) -> bool:
        return self._upper_bound > 1 or self._upper_bound == -1

    @property
    def required(self) -> bool:
        return self._lower_bound >= 1

    def is_override_of(self, some_operation: EOperation) -> bool:
        if self.name != some_operation.name:
            return False
        own_class = self._e_containing_class
        other_class = some_operation.e_containing_class
        if own_class is None or other_class is None:
            return False
        if not (other_class.is_super_type_of(own_class) and other_class is not own_class):
            return False
        if len(self._e_parameters) != len(some_operation.e_parameters):
            return False
        for own_param, other_param in zip(self._e_parameters, some_operation.e_parameters):
            if own_param.e_type is not other_param.e_type:
                return False
        return True
