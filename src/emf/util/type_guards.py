"""Type guards for Ecore objects.

Mirrors ``src/util/TypeGuards.ts``. In Python these are thin ``isinstance``
helpers (plus instance-of / cast / filter utilities over EClasses).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeGuard

from emf.ecore.annotation import EAnnotation
from emf.ecore.classifier import EClass, EClassifier, EDataType, EEnum
from emf.ecore.eobject import EObject
from emf.ecore.factory import EFactory
from emf.ecore.feature import EAttribute, EReference, EStructuralFeature
from emf.ecore.operation import EOperation, EParameter
from emf.ecore.package import EPackage

if TYPE_CHECKING:
    from collections.abc import Iterable


def is_eobject(obj: Any) -> TypeGuard[EObject]:
    return isinstance(obj, EObject)


def is_eclass(obj: Any) -> TypeGuard[EClass]:
    return isinstance(obj, EClass)


def is_edatatype(obj: Any) -> TypeGuard[EDataType]:
    return isinstance(obj, EDataType)


def is_eenum(obj: Any) -> TypeGuard[EEnum]:
    return isinstance(obj, EEnum)


def is_eattribute(obj: Any) -> TypeGuard[EAttribute]:
    return isinstance(obj, EAttribute)


def is_ereference(obj: Any) -> TypeGuard[EReference]:
    return isinstance(obj, EReference)


def is_epackage(obj: Any) -> TypeGuard[EPackage]:
    return isinstance(obj, EPackage)


def is_efactory(obj: Any) -> TypeGuard[EFactory]:
    return isinstance(obj, EFactory)


def is_eoperation(obj: Any) -> TypeGuard[EOperation]:
    return isinstance(obj, EOperation)


def is_eparameter(obj: Any) -> TypeGuard[EParameter]:
    return isinstance(obj, EParameter)


def is_eannotation(obj: Any) -> TypeGuard[EAnnotation]:
    return isinstance(obj, EAnnotation)


def is_estructural_feature(obj: Any) -> TypeGuard[EStructuralFeature]:
    return isinstance(obj, EStructuralFeature)


def is_eclassifier(obj: Any) -> TypeGuard[EClassifier]:
    return isinstance(obj, EClassifier)


def is_instance_of(eobject: EObject | None, eclass: EClass) -> bool:
    """Whether ``eobject``'s meta class is ``eclass`` or one of its subtypes."""
    if eobject is None:
        return False
    object_class = eobject.e_class()
    if object_class is None:
        return False
    return object_class is eclass or eclass in object_class.e_all_super_types()


def as_instance_of(eobject: EObject | None, eclass: EClass) -> EObject | None:
    return eobject if is_instance_of(eobject, eclass) else None


def filter_by_type(objects: Iterable[EObject], eclass: EClass) -> list[EObject]:
    return [obj for obj in objects if is_instance_of(obj, eclass)]
