"""Tests for the plugin/extension registry and decorators (Phase 7)."""

from __future__ import annotations

import pytest

from emf.registry import (
    Extension,
    ExtensionPoint,
    ExtensionPoints,
    PluginRegistry,
    Registry,
    initialize_standard_extension_points,
    register_package,
    scan_and_register_plugins,
)


def test_define_and_add_extension() -> None:
    reg = PluginRegistry()
    reg.define_extension_point(ExtensionPoint("my.point", "My Point"))
    reg.add_extension(Extension(point="my.point", plugin="p1", contribution={"x": 1}))
    assert reg.get_contributions("my.point") == [{"x": 1}]


def test_duplicate_extension_point_raises() -> None:
    reg = PluginRegistry()
    reg.define_extension_point(ExtensionPoint("dup", "Dup"))
    with pytest.raises(ValueError):
        reg.define_extension_point(ExtensionPoint("dup", "Dup"))


def test_add_to_undefined_point_raises() -> None:
    reg = PluginRegistry()
    with pytest.raises(ValueError):
        reg.add_extension(Extension(point="nope", plugin="p", contribution={}))


def test_schema_validation() -> None:
    reg = PluginRegistry()
    reg.define_extension_point(ExtensionPoint("p", "P", {"required": ["uri"]}))
    with pytest.raises(ValueError):
        reg.add_extension(Extension(point="p", plugin="x", contribution={"other": 1}))
    reg.add_extension(Extension(point="p", plugin="x", contribution={"uri": "http://u"}))
    assert len(reg.get_extensions("p")) == 1


def test_listener_notified() -> None:
    reg = PluginRegistry()
    reg.define_extension_point(ExtensionPoint("p", "P"))
    seen: list[Extension] = []

    class _Listener:
        def on_extension_added(self, extension: Extension) -> None:
            seen.append(extension)

        def on_extension_removed(self, extension: Extension) -> None:
            pass

    reg.add_extension_listener("p", _Listener())
    reg.add_extension(Extension(point="p", plugin="x", contribution={}))
    assert len(seen) == 1


def test_initialize_standard_points_idempotent() -> None:
    reg = PluginRegistry()
    initialize_standard_extension_points(reg)
    initialize_standard_extension_points(reg)
    assert reg.get_extension_point(ExtensionPoints.GENERATED_PACKAGE) is not None
    assert reg.get_extension_point(ExtensionPoints.URI_MAPPING) is not None


def test_register_package_decorator_and_scan() -> None:
    # scan_and_register_plugins registers with the global Registry.
    initialize_standard_extension_points(Registry)
    uri = "http://example.com/test_register_package_decorator_and_scan"

    @register_package(uri=uri)
    class MyPackage:
        pass

    scan_and_register_plugins([MyPackage])
    contributions = Registry.get_contributions(ExtensionPoints.GENERATED_PACKAGE)
    assert any(c["uri"] == uri for c in contributions)
    assert any(c.get("package_class") is MyPackage for c in contributions)
