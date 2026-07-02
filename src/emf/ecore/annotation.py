"""EAnnotation — arbitrary metadata attached to a model element.

Mirrors ``src/EAnnotation.ts``. ``details`` is a real :class:`EMap` of
``EStringToStringMapEntry`` objects, lazily created from the Ecore bootstrap.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from emf.ecore.named_element import EModelElement

if TYPE_CHECKING:
    from emf.collections.emap import EMap
    from emf.ecore.eobject import EObject


class EAnnotation(EModelElement):
    """Key/value metadata identified by a ``source`` URI."""

    _OWN_E_FEATURES = {
        "source": "source",
        "details": "details",
        "eModelElement": "e_model_element",
    }

    def __init__(self, source: str | None = None) -> None:
        super().__init__()
        self._source = source
        self._details: EMap[str, str] | None = None
        self._e_model_element: EModelElement | None = None
        self._contents: list[EObject] = []
        self._references: list[EObject] = []

    @property
    def source(self) -> str | None:
        return self._source

    @source.setter
    def source(self, value: str | None) -> None:
        self._source = value

    @property
    def details(self) -> EMap[str, str]:
        if self._details is None:
            from emf.collections.emap import EMap
            from emf.metamodel.ecore_package import get_ecore_package

            pkg = get_ecore_package()
            entry_class = pkg.estringtostringmapentry_class
            details_feature = pkg.eannotation_class.get_e_structural_feature("details")
            assert details_feature is not None
            self._details = EMap(self, details_feature, entry_class)  # type: ignore[arg-type]
        return self._details

    @property
    def e_model_element(self) -> EModelElement | None:
        return self._e_model_element

    @e_model_element.setter
    def e_model_element(self, value: EModelElement | None) -> None:
        self._e_model_element = value

    @property
    def contents(self) -> list[EObject]:
        return self._contents

    @property
    def references(self) -> list[EObject]:
        return self._references
