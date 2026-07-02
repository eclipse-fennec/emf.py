"""Ecore metamodel: the core classes used to describe and instantiate models."""

from emf.ecore.annotation import EAnnotation
from emf.ecore.classifier import (
    EClass,
    EClassifier,
    EDataType,
    EEnum,
    EEnumLiteral,
)
from emf.ecore.datatypes import EcoreDataTypes
from emf.ecore.eobject import DynamicEObject, EObject
from emf.ecore.factory import EFactory
from emf.ecore.feature import EAttribute, EReference, EStructuralFeature
from emf.ecore.named_element import EModelElement, ENamedElement
from emf.ecore.operation import EOperation, EParameter
from emf.ecore.package import EPackage

__all__ = [
    "EObject",
    "DynamicEObject",
    "EModelElement",
    "ENamedElement",
    "EClassifier",
    "EClass",
    "EDataType",
    "EEnum",
    "EEnumLiteral",
    "EStructuralFeature",
    "EAttribute",
    "EReference",
    "EPackage",
    "EFactory",
    "EOperation",
    "EParameter",
    "EAnnotation",
    "EcoreDataTypes",
]
