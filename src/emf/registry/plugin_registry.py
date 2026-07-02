"""PluginRegistry — Eclipse-style extension points and extensions.

Mirrors ``src/registry/PluginRegistry.ts``. A singleton registry maps extension
points to contributed extensions, with listeners and optional schema validation.
``register_plugin`` is synchronous here (the TS version is async).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ExtensionPoint:
    """An extension point definition (akin to a ``.exsd`` schema)."""

    id: str
    name: str
    schema: dict[str, Any] | None = None


@dataclass(frozen=True)
class Extension:
    """A contribution to an extension point (akin to ``<extension>``)."""

    point: str
    plugin: str
    contribution: Any
    id: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass
class PluginDescriptor:
    """A plugin descriptor (akin to ``MANIFEST.MF``)."""

    id: str
    name: str
    version: str
    activator: Callable[[], None] | None = None
    extensions: list[ExtensionConfiguration] = field(default_factory=list)


@dataclass
class ExtensionConfiguration:
    point: str
    contribution: Any
    metadata: dict[str, Any] | None = None


class ExtensionListener(Protocol):
    def on_extension_added(self, extension: Extension) -> None: ...
    def on_extension_removed(self, extension: Extension) -> None: ...


class PluginRegistry:
    """Central registry of extension points, extensions, and plugins."""

    _instance: PluginRegistry | None = None

    def __init__(self) -> None:
        self._extension_points: dict[str, ExtensionPoint] = {}
        self._extensions: dict[str, list[Extension]] = {}
        self._plugins: dict[str, PluginDescriptor] = {}
        self._listeners: dict[str, set[ExtensionListener]] = {}

    @classmethod
    def get_instance(cls) -> PluginRegistry:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def define_extension_point(self, point: ExtensionPoint) -> None:
        if point.id in self._extension_points:
            raise ValueError(f"Extension point '{point.id}' already defined")
        self._extension_points[point.id] = point
        self._extensions[point.id] = []

    def register_plugin(self, plugin: PluginDescriptor) -> None:
        if plugin.id in self._plugins:
            raise ValueError(f"Plugin '{plugin.id}' already registered")
        self._plugins[plugin.id] = plugin
        for ext_config in plugin.extensions:
            self.add_extension(
                Extension(
                    point=ext_config.point,
                    plugin=plugin.id,
                    contribution=ext_config.contribution,
                    metadata=ext_config.metadata,
                )
            )
        if plugin.activator is not None:
            plugin.activator()

    def add_extension(self, extension: Extension) -> None:
        point = self._extension_points.get(extension.point)
        if point is None:
            raise ValueError(f"Extension point '{extension.point}' not defined")
        if point.schema is not None:
            self._validate_extension(extension, point.schema)
        self._extensions[extension.point].append(extension)
        for listener in self._listeners.get(extension.point, set()):
            listener.on_extension_added(extension)

    def remove_extension(self, point: str, plugin: str) -> None:
        extensions = self._extensions.get(point)
        if not extensions:
            return
        for i, ext in enumerate(extensions):
            if ext.plugin == plugin:
                removed = extensions.pop(i)
                for listener in self._listeners.get(point, set()):
                    listener.on_extension_removed(removed)
                return

    def get_extensions(self, point_id: str) -> list[Extension]:
        return list(self._extensions.get(point_id, []))

    def get_contributions(self, point_id: str) -> list[Any]:
        return [ext.contribution for ext in self.get_extensions(point_id)]

    def add_extension_listener(self, point_id: str, listener: ExtensionListener) -> None:
        self._listeners.setdefault(point_id, set()).add(listener)

    def remove_extension_listener(self, point_id: str, listener: ExtensionListener) -> None:
        listeners = self._listeners.get(point_id)
        if listeners is not None:
            listeners.discard(listener)

    def get_plugins(self) -> list[PluginDescriptor]:
        return list(self._plugins.values())

    def get_extension_point(self, point_id: str) -> ExtensionPoint | None:
        return self._extension_points.get(point_id)

    def get_extension_points(self) -> list[ExtensionPoint]:
        return list(self._extension_points.values())

    def _validate_extension(self, extension: Extension, schema: dict[str, Any]) -> None:
        for field_name in schema.get("required", []):
            contribution = extension.contribution
            present = (
                field_name in contribution
                if isinstance(contribution, dict)
                else hasattr(contribution, field_name)
            )
            if not present:
                raise ValueError(
                    f"Extension to '{extension.point}' missing required field '{field_name}'"
                )


#: The global plugin registry (``Platform.getExtensionRegistry()`` analog).
Registry = PluginRegistry.get_instance()
