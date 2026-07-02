"""EMFPy — Eclipse EMF / Ecore for Python.

A port of the Eclipse Modeling Framework (EMF) Core metamodel and runtime,
derived from the TypeScript reference (``EMFTs/emfts``) for structure and tested
behavior, and from the original Java sources (``org.eclipse.emf``) for semantics.

The public API is assembled here as the implementation lands, mirroring
``src/index.ts`` of the TypeScript reference. See ``PLAN.md`` for the roadmap and
the naming convention (Pythonic ``snake_case``; Java getters/setters become
properties; EMF class names are kept).
"""

__version__ = "0.1.0.dev0"

from emf.collections import EList, EMap, EObjectContainmentEList, EObjectEList
from emf.ecore import (
    DynamicEObject,
    EAnnotation,
    EAttribute,
    EClass,
    EClassifier,
    EcoreDataTypes,
    EDataType,
    EEnum,
    EEnumLiteral,
    EFactory,
    EModelElement,
    ENamedElement,
    EObject,
    EOperation,
    EPackage,
    EParameter,
    EReference,
    EStructuralFeature,
)
from emf.metamodel import (
    ECORE_NS_URI,
    EcoreFactory,
    EcorePackage,
    get_ecore_package,
)
from emf.notify import (
    Adapter,
    AdapterImpl,
    BasicNotifier,
    EContentAdapter,
    Notification,
    NotificationType,
    Notifier,
)
from emf.registry import (
    ExtensionPoints,
    PackageRegistry,
    PluginRegistry,
    Registry,
    package_registry,
)
from emf.resource import (
    URI,
    BasicResource,
    BasicResourceSet,
    EProxyImpl,
    Resource,
    ResourceSet,
    URIConverter,
)
from emf.serialization.json import JSONResource, JSONResourceFactory, JSONSave
from emf.serialization.xmi import (
    XMIResource,
    XMIResourceFactory,
    XMLResource,
    XMLResourceFactory,
)
from emf.util import EcoreUtil

__all__ = [
    "__version__",
    # collections
    "EList",
    "EObjectContainmentEList",
    "EObjectEList",
    "EMap",
    # ecore metamodel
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
    # notification
    "Notification",
    "NotificationType",
    "Adapter",
    "AdapterImpl",
    "Notifier",
    "BasicNotifier",
    "EContentAdapter",
    # metamodel bootstrap + registry
    "get_ecore_package",
    "EcorePackage",
    "EcoreFactory",
    "ECORE_NS_URI",
    "PackageRegistry",
    "package_registry",
    "PluginRegistry",
    "Registry",
    "ExtensionPoints",
    # util
    "EcoreUtil",
    # resources
    "URI",
    "Resource",
    "BasicResource",
    "ResourceSet",
    "BasicResourceSet",
    "URIConverter",
    "EProxyImpl",
    # serialization
    "JSONResource",
    "JSONResourceFactory",
    "JSONSave",
    "XMLResource",
    "XMIResource",
    "XMLResourceFactory",
    "XMIResourceFactory",
]
