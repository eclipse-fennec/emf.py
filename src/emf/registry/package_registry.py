"""Global EPackage registry — namespace URI → EPackage lookup.

Mirrors the registry from ``src/EPackage.ts`` (``EPackageRegistry.INSTANCE``) and
the ``registerPackage`` helper. The extension/plugin-aware variant
(``registry/PackageRegistry.ts``) builds on the plugin system and arrives in
Phase 7. Like the reference, registering a package also recursively registers
its subpackages by their own nsURI (an intentional enhancement over Java EMF).
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from emf.ecore.factory import EFactory
    from emf.ecore.package import EPackage


class PackageRegistry:
    """Maps namespace URIs to their :class:`EPackage`."""

    #: The global registry instance (``EPackage.Registry.INSTANCE`` in EMF).
    INSTANCE: PackageRegistry

    def __init__(self) -> None:
        self._packages: dict[str, EPackage] = {}

    def set(self, ns_uri: str, package: EPackage) -> None:
        self._packages[ns_uri] = package
        self._register_subpackages(package)

    def register_package(self, package: EPackage) -> None:
        """Register ``package`` under its own nsURI (if it has one)."""
        if package.ns_uri:
            self.set(package.ns_uri, package)

    def get_e_package(self, ns_uri: str) -> EPackage | None:
        return self._packages.get(ns_uri)

    def get_e_factory(self, ns_uri: str) -> EFactory | None:
        package = self._packages.get(ns_uri)
        return package.e_factory_instance if package is not None else None

    def has(self, ns_uri: str) -> bool:
        return ns_uri in self._packages

    def delete(self, ns_uri: str) -> bool:
        return self._packages.pop(ns_uri, None) is not None

    def keys(self) -> Iterator[str]:
        return iter(self._packages.keys())

    def values(self) -> Iterator[EPackage]:
        return iter(self._packages.values())

    def _register_subpackages(self, package: EPackage) -> None:
        for sub in package.e_subpackages:
            if sub.ns_uri:
                self._packages[sub.ns_uri] = sub
            self._register_subpackages(sub)

    # Pythonic conveniences
    def __contains__(self, ns_uri: str) -> bool:
        return ns_uri in self._packages

    def __getitem__(self, ns_uri: str) -> EPackage | None:
        return self._packages.get(ns_uri)


PackageRegistry.INSTANCE = PackageRegistry()

#: Module-level alias for the global registry.
package_registry = PackageRegistry.INSTANCE
