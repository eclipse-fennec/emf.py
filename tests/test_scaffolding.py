"""Smoke test verifying the package skeleton imports and is laid out as planned."""

import importlib

import emf


def test_package_imports_and_has_version() -> None:
    assert isinstance(emf.__version__, str)
    assert emf.__version__


def test_planned_subpackages_exist() -> None:
    for sub in (
        "emf.ecore",
        "emf.collections",
        "emf.runtime",
        "emf.notify",
        "emf.resource",
        "emf.serialization",
        "emf.serialization.json",
        "emf.serialization.xmi",
        "emf.registry",
        "emf.metamodel",
        "emf.util",
    ):
        assert importlib.import_module(sub) is not None
