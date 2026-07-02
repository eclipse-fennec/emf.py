"""Resources: URIs, persistent documents, resource sets, and proxies."""

from emf.resource.basic_resource import BasicResource
from emf.resource.eproxy import EProxyImpl
from emf.resource.resource import (
    INSTANCE_FACTORY_REGISTRY,
    Resource,
    ResourceFactory,
    ResourceFactoryRegistry,
)
from emf.resource.resource_set import (
    BasicResourceSet,
    DefaultURIConverter,
    ResourceSet,
    SyntheticPackageResource,
    URIConverter,
)
from emf.resource.uri import URI

__all__ = [
    "URI",
    "Resource",
    "ResourceFactory",
    "ResourceFactoryRegistry",
    "INSTANCE_FACTORY_REGISTRY",
    "BasicResource",
    "ResourceSet",
    "BasicResourceSet",
    "URIConverter",
    "DefaultURIConverter",
    "SyntheticPackageResource",
    "EProxyImpl",
]
