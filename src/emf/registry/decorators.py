"""Class decorators for declaring EMF plugins and extensions.

Mirrors ``src/registry/Decorators.ts`` (the EMFTS alternative to ``plugin.xml``).
Decorators record metadata on the class; :func:`scan_and_register_plugins` then
registers them with the global :data:`~emf.registry.plugin_registry.Registry`.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, TypeVar

from emf.registry.extension_points import ExtensionPoints
from emf.registry.plugin_registry import (
    ExtensionConfiguration,
    PluginDescriptor,
    Registry,
)

T = TypeVar("T", bound=type)

_PLUGIN_META = "_emf_plugin_meta"
_EXTENSION_META = "_emf_extension_meta"


def _add_extension(target: type, config: ExtensionConfiguration) -> None:
    existing: list[ExtensionConfiguration] = getattr(target, _EXTENSION_META, [])
    if _EXTENSION_META not in target.__dict__:
        existing = list(existing)
    existing.append(config)
    setattr(target, _EXTENSION_META, existing)


def emf_plugin(*, id: str, name: str, version: str) -> Any:
    """Mark a class as an EMF plugin."""

    def decorator(target: T) -> T:
        setattr(target, _PLUGIN_META, {"id": id, "name": name, "version": version})
        return target

    return decorator


def register_package(*, uri: str, gen_model: str | None = None) -> Any:
    """Register a generated package (``generated_package`` extension)."""

    def decorator(target: T) -> T:
        _add_extension(
            target,
            ExtensionConfiguration(
                point=ExtensionPoints.GENERATED_PACKAGE,
                contribution={
                    "uri": uri,
                    "package_class": target,
                    "gen_model": gen_model,
                },
            ),
        )
        return target

    return decorator


def dynamic_package(*, uri: str, location: str) -> Any:
    """Register a dynamic package (``dynamic_package`` extension)."""

    def decorator(target: T) -> T:
        _add_extension(
            target,
            ExtensionConfiguration(
                point=ExtensionPoints.DYNAMIC_PACKAGE,
                contribution={"uri": uri, "location": location},
            ),
        )
        return target

    return decorator


def register_factory(*, uri: str) -> Any:
    """Register a resource factory (``factory_override`` extension)."""

    def decorator(target: T) -> T:
        _add_extension(
            target,
            ExtensionConfiguration(
                point=ExtensionPoints.FACTORY_OVERRIDE,
                contribution={"uri": uri, "factory": target},
            ),
        )
        return target

    return decorator


def uri_mapping(*, source: str, target: str) -> Any:
    """Register a URI mapping (``uri_mapping`` extension)."""

    def decorator(cls: T) -> T:
        _add_extension(
            cls,
            ExtensionConfiguration(
                point=ExtensionPoints.URI_MAPPING,
                contribution={"source": source, "target": target},
            ),
        )
        return cls

    return decorator


def scan_and_register_plugins(classes: Iterable[type]) -> None:
    """Register every decorated class with the global registry."""
    for cls in classes:
        plugin = cls.__dict__.get(_PLUGIN_META)
        extensions = cls.__dict__.get(_EXTENSION_META)
        if plugin or extensions:
            Registry.register_plugin(
                PluginDescriptor(
                    id=(plugin or {}).get("id", f"auto.{cls.__name__}"),
                    name=(plugin or {}).get("name", cls.__name__),
                    version=(plugin or {}).get("version", "1.0.0"),
                    extensions=list(extensions or []),
                )
            )
