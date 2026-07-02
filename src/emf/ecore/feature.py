"""EStructuralFeature, EAttribute, EReference.

Mirrors ``src/EStructuralFeature.ts``, ``EAttribute.ts``, ``EReference.ts``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from emf.ecore.named_element import ENamedElement

if TYPE_CHECKING:
    from emf.ecore.classifier import EClass, EClassifier, EDataType


class EStructuralFeature(ENamedElement):
    """Base for attributes and references: a typed, multiplicity-bearing slot."""

    _OWN_E_FEATURES = {
        "lowerBound": "lower_bound",
        "upperBound": "upper_bound",
        "eType": "e_type",
        "changeable": "changeable",
        "volatile": "volatile",
        "transient": "transient",
        "defaultValueLiteral": "default_value_literal",
        "unsettable": "unsettable",
        "derived": "derived",
    }

    def __init__(self, name: str | None = None, e_type: EClassifier | None = None) -> None:
        super().__init__(name)
        self._e_type = e_type
        self._lower_bound = 0
        self._upper_bound = 1
        self._changeable = True
        self._volatile = False
        self._transient = False
        self._unsettable = False
        self._derived = False
        self._default_value_literal: str | None = None
        self._e_containing_class: EClass | None = None

    # flags
    @property
    def changeable(self) -> bool:
        return self._changeable

    @changeable.setter
    def changeable(self, value: bool) -> None:
        self._changeable = value

    @property
    def volatile(self) -> bool:
        return self._volatile

    @volatile.setter
    def volatile(self, value: bool) -> None:
        self._volatile = value

    @property
    def transient(self) -> bool:
        return self._transient

    @transient.setter
    def transient(self, value: bool) -> None:
        self._transient = value

    @property
    def unsettable(self) -> bool:
        return self._unsettable

    @unsettable.setter
    def unsettable(self, value: bool) -> None:
        self._unsettable = value

    @property
    def derived(self) -> bool:
        return self._derived

    @derived.setter
    def derived(self, value: bool) -> None:
        self._derived = value

    # type
    @property
    def e_type(self) -> EClassifier | None:
        return self._e_type

    @e_type.setter
    def e_type(self, value: EClassifier | None) -> None:
        self._e_type = value

    @property
    def e_containing_class(self) -> EClass | None:
        return self._e_containing_class

    # multiplicity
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

    # default value
    @property
    def default_value_literal(self) -> str | None:
        return self._default_value_literal

    @default_value_literal.setter
    def default_value_literal(self, value: str | None) -> None:
        self._default_value_literal = value

    @property
    def default_value(self) -> Any:
        if self.many:
            return None
        e_type = self._e_type
        # ``e_type`` may still be an unresolved proxy (which has no default_value).
        if e_type is None or not hasattr(e_type, "default_value"):
            return None
        # An explicit defaultValueLiteral wins: parse it through the data type
        # (mirrors EMF, where eGet falls back to a literal-derived default).
        literal = self._default_value_literal
        if literal is not None:
            from emf.ecore.classifier import EDataType

            if isinstance(e_type, EDataType):
                try:
                    return _shared_factory().create_from_string(e_type, literal)
                except (ValueError, TypeError):
                    pass  # malformed literal → fall back to the type default
        return e_type.default_value

    @property
    def feature_id(self) -> int:
        """Index of this feature in its containing class's full feature list."""
        if self._e_containing_class is None:
            return -1
        return self._e_containing_class.get_feature_id(self)


class EAttribute(EStructuralFeature):
    """A data-valued feature."""

    _OWN_E_FEATURES = {"iD": "id"}

    def __init__(self, name: str | None = None, e_type: EDataType | None = None) -> None:
        super().__init__(name, e_type)
        self._id = False

    @property
    def id(self) -> bool:
        """Whether this attribute is the ID attribute of its class."""
        return self._id

    @id.setter
    def id(self, value: bool) -> None:
        self._id = value

    @property
    def e_attribute_type(self) -> EDataType | None:
        from emf.ecore.classifier import EDataType

        return self._e_type if isinstance(self._e_type, EDataType) else None


class EReference(EStructuralFeature):
    """An object-valued feature; may be containment and/or bidirectional."""

    _OWN_E_FEATURES = {
        "containment": "containment",
        "resolveProxies": "resolve_proxies",
        "eOpposite": "e_opposite",
    }

    def __init__(self, name: str | None = None, e_type: EClass | None = None) -> None:
        super().__init__(name, e_type)
        self._containment = False
        self._resolve_proxies = True
        self._e_opposite: EReference | None = None
        self._e_keys: list[EAttribute] = []

    @property
    def containment(self) -> bool:
        return self._containment

    @containment.setter
    def containment(self, value: bool) -> None:
        self._containment = value

    @property
    def container(self) -> bool:
        """A reference is a container iff its opposite is a containment."""
        opposite = self._e_opposite
        return opposite is not None and opposite.containment

    @property
    def resolve_proxies(self) -> bool:
        return self._resolve_proxies

    @resolve_proxies.setter
    def resolve_proxies(self, value: bool) -> None:
        self._resolve_proxies = value

    @property
    def e_opposite(self) -> EReference | None:
        return self._e_opposite

    @e_opposite.setter
    def e_opposite(self, value: EReference | None) -> None:
        if self._e_opposite is value:
            return
        # Detach the previous opposite's back-link, then wire both directions.
        old = self._e_opposite
        if old is not None and old.e_opposite is self:
            old._e_opposite = None
        self._e_opposite = value
        if value is not None and value.e_opposite is not self:
            value.e_opposite = self

    @property
    def e_reference_type(self) -> EClass | None:
        from emf.ecore.classifier import EClass

        return self._e_type if isinstance(self._e_type, EClass) else None

    @property
    def e_keys(self) -> list[EAttribute]:
        return self._e_keys


#: Lazily-created factory used only for its (stateless) literal-conversion logic.
_SHARED_FACTORY: Any = None


def _shared_factory() -> Any:
    """A process-wide ``EFactory`` for ``create_from_string`` (no instance state)."""
    global _SHARED_FACTORY
    if _SHARED_FACTORY is None:
        from emf.ecore.factory import EFactory

        _SHARED_FACTORY = EFactory()
    return _SHARED_FACTORY
