"""EPackage — a namespace-identified container of classifiers.

Mirrors ``src/EPackage.ts`` (the registry itself lives in Phase 2).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from emf.collections.elist import EList
from emf.ecore.classifier import EClassifier
from emf.ecore.named_element import ENamedElement

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.ecore.factory import EFactory


class _ClassifiersEList(EList[EClassifier]):
    """Containment list maintaining the inverse ``classifier.e_package`` link."""

    def _did_add(self, index: int, element: EClassifier) -> None:
        element._e_package = self._owner  # type: ignore[assignment]
        super()._did_add(index, element)

    def _did_add_many(self, index: int, elements: list[EClassifier]) -> None:
        for element in elements:
            element._e_package = self._owner  # type: ignore[assignment]
        super()._did_add_many(index, elements)

    def _did_set(self, index: int, new_element: EClassifier, old_element: EClassifier) -> None:
        old_element._e_package = None
        new_element._e_package = self._owner  # type: ignore[assignment]
        super()._did_set(index, new_element, old_element)

    def _did_remove(self, index: int, element: EClassifier) -> None:
        element._e_package = None
        super()._did_remove(index, element)

    def _did_clear(self, old_data: list[EClassifier]) -> None:
        for element in old_data:
            element._e_package = None
        super()._did_clear(old_data)


class _SubpackagesEList(EList["EPackage"]):
    """Containment list maintaining the inverse ``package.e_super_package`` link."""

    def _did_add(self, index: int, element: EPackage) -> None:
        element._e_super_package = self._owner  # type: ignore[assignment]
        super()._did_add(index, element)

    def _did_add_many(self, index: int, elements: list[EPackage]) -> None:
        for element in elements:
            element._e_super_package = self._owner  # type: ignore[assignment]
        super()._did_add_many(index, elements)

    def _did_set(self, index: int, new_element: EPackage, old_element: EPackage) -> None:
        old_element._e_super_package = None
        new_element._e_super_package = self._owner  # type: ignore[assignment]
        super()._did_set(index, new_element, old_element)

    def _did_remove(self, index: int, element: EPackage) -> None:
        element._e_super_package = None
        super()._did_remove(index, element)

    def _did_clear(self, old_data: list[EPackage]) -> None:
        for element in old_data:
            element._e_super_package = None
        super()._did_clear(old_data)


class EPackage(ENamedElement):
    """A container for classifiers, identified by its namespace URI."""

    _OWN_E_FEATURES = {
        "nsURI": "ns_uri",
        "nsPrefix": "ns_prefix",
        "eClassifiers": "e_classifiers",
        "eSubpackages": "e_subpackages",
        "eFactoryInstance": "e_factory_instance",
    }

    def __init__(
        self,
        name: str | None = None,
        ns_uri: str | None = None,
        ns_prefix: str | None = None,
    ) -> None:
        super().__init__(name)
        self._ns_uri = ns_uri
        self._ns_prefix = ns_prefix
        self._e_factory_instance: EFactory | None = None
        self._e_classifiers: _ClassifiersEList = _ClassifiersEList(self)
        self._e_subpackages: _SubpackagesEList = _SubpackagesEList(self)
        self._e_super_package: EPackage | None = None

    @property
    def ns_uri(self) -> str | None:
        return self._ns_uri

    @ns_uri.setter
    def ns_uri(self, value: str | None) -> None:
        self._ns_uri = value

    @property
    def ns_prefix(self) -> str | None:
        return self._ns_prefix

    @ns_prefix.setter
    def ns_prefix(self, value: str | None) -> None:
        self._ns_prefix = value

    @property
    def e_factory_instance(self) -> EFactory:
        if self._e_factory_instance is None:
            from emf.ecore.factory import EFactory

            self._e_factory_instance = EFactory(self)
        return self._e_factory_instance

    @e_factory_instance.setter
    def e_factory_instance(self, value: EFactory) -> None:
        self._e_factory_instance = value
        value.e_package = self

    @property
    def e_classifiers(self) -> EList[EClassifier]:
        return self._e_classifiers

    @property
    def e_subpackages(self) -> EList[EPackage]:
        return self._e_subpackages

    @property
    def e_super_package(self) -> EPackage | None:
        return self._e_super_package

    def get_e_classifier(self, name: str) -> EClassifier | None:
        for classifier in self._e_classifiers:
            if classifier.name == name:
                return classifier
        return None

    def e_contents(self) -> list[EObject]:
        # Containment navigation over the known attributes (the metamodel objects
        # are not yet fully reflective; see PLAN.md Phase 5/6).
        contents: list[EObject] = list(self._e_annotations)
        contents.extend(self._e_classifiers)
        contents.extend(self._e_subpackages)
        return contents
