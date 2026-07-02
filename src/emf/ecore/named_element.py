"""EModelElement and ENamedElement — annotation + name carriers.

Mirrors ``src/EModelElement.ts`` and ``src/ENamedElement.ts``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from emf.ecore.eobject import ReflectiveEObject

if TYPE_CHECKING:
    from emf.ecore.annotation import EAnnotation


class EModelElement(ReflectiveEObject):
    """A model element that can carry annotations."""

    _OWN_E_FEATURES = {"eAnnotations": "e_annotations"}

    def __init__(self) -> None:
        super().__init__()
        self._e_annotations: list[EAnnotation] = []

    @property
    def e_annotations(self) -> list[EAnnotation]:
        return self._e_annotations

    def get_e_annotation(self, source: str | None) -> EAnnotation | None:
        """Return the annotation whose ``source`` matches, or ``None``."""
        for annotation in self._e_annotations:
            if annotation.source == source:
                return annotation
        return None


class ENamedElement(EModelElement):
    """A model element that has a name."""

    _OWN_E_FEATURES = {"name": "name"}

    def __init__(self, name: str | None = None) -> None:
        super().__init__()
        self._name = name

    @property
    def name(self) -> str | None:
        return self._name

    @name.setter
    def name(self, value: str | None) -> None:
        self._name = value
