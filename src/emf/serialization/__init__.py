"""Serialization backends (JSON; XMI lands in Phase 6)."""

from emf.serialization.json import JSONResource, JSONResourceFactory, JSONSave
from emf.serialization.xmi import (
    XMIResource,
    XMIResourceFactory,
    XMLResource,
    XMLResourceFactory,
)

__all__ = [
    "JSONResource",
    "JSONResourceFactory",
    "JSONSave",
    "XMLResource",
    "XMIResource",
    "XMLResourceFactory",
    "XMIResourceFactory",
]
