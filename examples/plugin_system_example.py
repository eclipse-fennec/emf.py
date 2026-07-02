"""EMFPy plugin-system example — Eclipse extension points via decorators.

Mirrors the EMFTS plugin system: declare contributions with decorators, then
register them with the global plugin :data:`~emf.registry.plugin_registry.Registry`.

Run with: ``python examples/plugin_system_example.py``
"""

from __future__ import annotations

from emf import EPackage
from emf.registry import (
    ExtensionPoints,
    Registry,
    initialize_standard_extension_points,
    register_package,
    scan_and_register_plugins,
    uri_mapping,
)


@register_package(uri="http://example.com/mymodel", gen_model="model/mymodel.genmodel")
class MyPackage:
    """A (would-be) generated package contribution."""

    def create(self) -> EPackage:
        return EPackage("mymodel", ns_uri="http://example.com/mymodel", ns_prefix="my")


@uri_mapping(source="platform:/resource", target="file:///workspace")
class WorkspaceMapping:
    pass


def main() -> None:
    print("=== EMFPy Plugin System Example ===\n")
    initialize_standard_extension_points(Registry)
    scan_and_register_plugins([MyPackage, WorkspaceMapping])

    print("Generated-package contributions:")
    for contrib in Registry.get_contributions(ExtensionPoints.GENERATED_PACKAGE):
        print(f"  uri={contrib['uri']} class={contrib['package_class'].__name__}")

    print("\nURI mappings:")
    for contrib in Registry.get_contributions(ExtensionPoints.URI_MAPPING):
        print(f"  {contrib['source']} -> {contrib['target']}")

    print(f"\nRegistered plugins: {[p.name for p in Registry.get_plugins()]}")
    print("\n[ok] Plugin system example completed!")


if __name__ == "__main__":
    main()
