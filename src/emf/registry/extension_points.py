"""Standard EMF extension points.

Mirrors ``src/registry/ExtensionPoints.ts``: the well-known extension-point ids
and their definitions, plus a helper to register them on a registry.
"""

from __future__ import annotations

from emf.registry.plugin_registry import ExtensionPoint, PluginRegistry


class ExtensionPoints:
    """Well-known extension-point ids (as in ``plugin.xml``)."""

    GENERATED_PACKAGE = "org.eclipse.emf.ecore.generated_package"
    DYNAMIC_PACKAGE = "org.eclipse.emf.ecore.dynamic_package"
    FACTORY_OVERRIDE = "org.eclipse.emf.ecore.factory_override"
    EXTENSION_PARSER = "org.eclipse.emf.ecore.extension_parser"
    PROTOCOL_PARSER = "org.eclipse.emf.ecore.protocol_parser"
    CONTENT_PARSER = "org.eclipse.emf.ecore.content_parser"
    URI_MAPPING = "org.eclipse.emf.ecore.uri_mapping"
    VALIDATION_DELEGATE = "org.eclipse.emf.ecore.validation_delegate"
    SETTING_DELEGATE = "org.eclipse.emf.ecore.setting_delegate"
    INVOCATION_DELEGATE = "org.eclipse.emf.ecore.invocation_delegate"


GENERATED_PACKAGE_POINT = ExtensionPoint(
    ExtensionPoints.GENERATED_PACKAGE,
    "Ecore Package Registry for Generated Packages",
    {"required": ["uri", "package_class"]},
)
DYNAMIC_PACKAGE_POINT = ExtensionPoint(
    ExtensionPoints.DYNAMIC_PACKAGE,
    "Ecore Package Registry for Dynamic Packages",
    {"required": ["uri", "location"]},
)
FACTORY_OVERRIDE_POINT = ExtensionPoint(
    ExtensionPoints.FACTORY_OVERRIDE, "Factory Override Registry", {"required": ["uri", "factory"]}
)
EXTENSION_PARSER_POINT = ExtensionPoint(ExtensionPoints.EXTENSION_PARSER, "URI Extension Parser")
PROTOCOL_PARSER_POINT = ExtensionPoint(ExtensionPoints.PROTOCOL_PARSER, "URI Protocol Parser")
CONTENT_PARSER_POINT = ExtensionPoint(ExtensionPoints.CONTENT_PARSER, "URI Content Parser")
URI_MAPPING_POINT = ExtensionPoint(
    ExtensionPoints.URI_MAPPING, "URI Mapping Registry", {"required": ["source", "target"]}
)
VALIDATION_DELEGATE_POINT = ExtensionPoint(
    ExtensionPoints.VALIDATION_DELEGATE, "Validation Delegate Registry"
)
SETTING_DELEGATE_POINT = ExtensionPoint(
    ExtensionPoints.SETTING_DELEGATE, "Setting Delegate Registry"
)
INVOCATION_DELEGATE_POINT = ExtensionPoint(
    ExtensionPoints.INVOCATION_DELEGATE, "Invocation Delegate Registry"
)

_STANDARD_POINTS = [
    GENERATED_PACKAGE_POINT,
    DYNAMIC_PACKAGE_POINT,
    FACTORY_OVERRIDE_POINT,
    EXTENSION_PARSER_POINT,
    PROTOCOL_PARSER_POINT,
    CONTENT_PARSER_POINT,
    URI_MAPPING_POINT,
    VALIDATION_DELEGATE_POINT,
    SETTING_DELEGATE_POINT,
    INVOCATION_DELEGATE_POINT,
]


def initialize_standard_extension_points(registry: PluginRegistry) -> None:
    """Define every standard extension point on ``registry`` (idempotent)."""
    for point in _STANDARD_POINTS:
        if registry.get_extension_point(point.id) is None:
            registry.define_extension_point(point)
