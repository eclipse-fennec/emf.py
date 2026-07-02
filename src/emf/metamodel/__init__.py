"""The self-describing Ecore metamodel bootstrap."""

from emf.metamodel.ecore_package import (
    ECORE_NS_PREFIX,
    ECORE_NS_URI,
    XML_TYPE_NS_URI,
    EcoreFactory,
    EcorePackage,
    get_ecore_package,
)

__all__ = [
    "ECORE_NS_URI",
    "ECORE_NS_PREFIX",
    "XML_TYPE_NS_URI",
    "EcorePackage",
    "EcoreFactory",
    "get_ecore_package",
]
