"""Predefined Ecore data types.

A convenience subset of the Ecore data types (mirroring ``EcoreDataTypes`` in
``runtime/``). The full, package-bound set is assembled in Phase 2 with the
Ecore bootstrap; these standalone instances are enough to build metamodels and
exercise the reflective API now.
"""

from __future__ import annotations

from emf.ecore.classifier import EDataType


class EcoreDataTypes:
    """Namespace of ready-to-use primitive/data types with EMF default values."""

    EString = EDataType("EString", instance_class_name="java.lang.String", default_value=None)
    EBoolean = EDataType("EBoolean", instance_class_name="boolean", default_value=False)
    EInt = EDataType("EInt", instance_class_name="int", default_value=0)
    ELong = EDataType("ELong", instance_class_name="long", default_value=0)
    EShort = EDataType("EShort", instance_class_name="short", default_value=0)
    EByte = EDataType("EByte", instance_class_name="byte", default_value=0)
    EFloat = EDataType("EFloat", instance_class_name="float", default_value=0.0)
    EDouble = EDataType("EDouble", instance_class_name="double", default_value=0.0)
    EChar = EDataType("EChar", instance_class_name="char", default_value=None)
    EDate = EDataType("EDate", instance_class_name="java.util.Date", default_value=None)
    EBigDecimal = EDataType(
        "EBigDecimal", instance_class_name="java.math.BigDecimal", default_value=None
    )
    EBigInteger = EDataType(
        "EBigInteger", instance_class_name="java.math.BigInteger", default_value=None
    )
    EJavaObject = EDataType(
        "EJavaObject", instance_class_name="java.lang.Object", default_value=None
    )
