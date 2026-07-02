"""Utilities: EcoreUtil helpers and isinstance type guards."""

from emf.util.ecore_util import EcoreUtil
from emf.util.type_guards import (
    as_instance_of,
    filter_by_type,
    is_eannotation,
    is_eattribute,
    is_eclass,
    is_eclassifier,
    is_edatatype,
    is_eenum,
    is_efactory,
    is_eobject,
    is_eoperation,
    is_epackage,
    is_eparameter,
    is_ereference,
    is_estructural_feature,
    is_instance_of,
)

__all__ = [
    "EcoreUtil",
    "is_eobject",
    "is_eclass",
    "is_edatatype",
    "is_eenum",
    "is_eattribute",
    "is_ereference",
    "is_epackage",
    "is_efactory",
    "is_eoperation",
    "is_eparameter",
    "is_eannotation",
    "is_estructural_feature",
    "is_eclassifier",
    "is_instance_of",
    "as_instance_of",
    "filter_by_type",
]
