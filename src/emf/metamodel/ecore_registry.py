"""Convenience accessors for the Ecore metamodel classes.

Mirrors ``src/ecore/EcoreRegistry.ts``. In the TS reference this indirection
breaks a circular import during bootstrap; in Python the functions simply
delegate to :func:`get_ecore_package`.
"""

from __future__ import annotations

from emf.ecore.classifier import EClass
from emf.metamodel.ecore_package import EcorePackage, get_ecore_package


def _pkg() -> EcorePackage:
    return get_ecore_package()


def get_eobject_class() -> EClass:
    return _pkg().eobject_class


def get_eclass_class() -> EClass:
    return _pkg().eclass_class


def get_epackage_class() -> EClass:
    return _pkg().epackage_class


def get_efactory_class() -> EClass:
    return _pkg().efactory_class


def get_eattribute_class() -> EClass:
    return _pkg().eattribute_class


def get_ereference_class() -> EClass:
    return _pkg().ereference_class


def get_estructural_feature_class() -> EClass:
    return _pkg().estructuralfeature_class


def get_edatatype_class() -> EClass:
    return _pkg().edatatype_class


def get_eoperation_class() -> EClass:
    return _pkg().eoperation_class


def get_eannotation_class() -> EClass:
    return _pkg().eannotation_class


def get_estring_to_string_map_entry_class() -> EClass:
    return _pkg().estringtostringmapentry_class


def get_eenum_class() -> EClass:
    return _pkg().eenum_class


def get_eenum_literal_class() -> EClass:
    return _pkg().eenumliteral_class
