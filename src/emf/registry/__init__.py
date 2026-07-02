"""Registries: package registry + Eclipse-style plugin/extension registry."""

from emf.registry.decorators import (
    dynamic_package,
    emf_plugin,
    register_factory,
    register_package,
    scan_and_register_plugins,
    uri_mapping,
)
from emf.registry.extension_points import (
    ExtensionPoints,
    initialize_standard_extension_points,
)
from emf.registry.package_registry import PackageRegistry, package_registry
from emf.registry.plugin_registry import (
    Extension,
    ExtensionConfiguration,
    ExtensionPoint,
    PluginDescriptor,
    PluginRegistry,
    Registry,
)

__all__ = [
    "PackageRegistry",
    "package_registry",
    "PluginRegistry",
    "Registry",
    "ExtensionPoint",
    "Extension",
    "ExtensionConfiguration",
    "PluginDescriptor",
    "ExtensionPoints",
    "initialize_standard_extension_points",
    "emf_plugin",
    "register_package",
    "dynamic_package",
    "register_factory",
    "uri_mapping",
    "scan_and_register_plugins",
]
