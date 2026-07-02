"""Port of ``tests/ExternalReference.test.ts`` — cross-document URI resolution."""

from __future__ import annotations

from emf import (
    ECORE_NS_URI,
    URI,
    BasicResourceSet,
    PackageRegistry,
    get_ecore_package,
)


def test_ecore_package_registered_globally() -> None:
    ecore = get_ecore_package()
    assert ecore.name == "ecore"
    assert ecore.ns_uri == ECORE_NS_URI
    assert PackageRegistry.INSTANCE.get_e_package(ECORE_NS_URI) is not None


def test_find_estring_via_classifier() -> None:
    ecore = get_ecore_package()
    estring = ecore.get_e_classifier("EString")
    assert estring is not None
    assert estring.name == "EString"


def test_resolve_external_uri_via_get_eobject() -> None:
    ecore = get_ecore_package()
    rs = BasicResourceSet()
    rs.get_package_registry().set(ECORE_NS_URI, ecore)
    resolved = rs.get_e_object(URI.create_uri(ECORE_NS_URI + "#//EString"), True)
    assert resolved is not None
    assert resolved.name == "EString"  # type: ignore[attr-defined]


def test_resolve_external_uri_via_delegated_resource() -> None:
    ecore = get_ecore_package()
    rs = BasicResourceSet()
    rs.get_package_registry().set(ECORE_NS_URI, ecore)
    resource = rs.get_resource(URI.create_uri(ECORE_NS_URI), False)
    assert resource is not None
    assert resource.get_contents().size() > 0
    first = resource.get_contents().get(0)
    assert first.name == "ecore"  # type: ignore[attr-defined]


def test_resolve_eclass_via_fragment_path() -> None:
    ecore = get_ecore_package()
    rs = BasicResourceSet()
    rs.get_package_registry().set(ECORE_NS_URI, ecore)
    resolved = rs.get_e_object(URI.create_uri(ECORE_NS_URI + "#//EClass"), True)
    assert resolved is not None
    assert resolved.name == "EClass"  # type: ignore[attr-defined]


def test_resolve_edatatype_via_fragment_path() -> None:
    ecore = get_ecore_package()
    rs = BasicResourceSet()
    rs.get_package_registry().set(ECORE_NS_URI, ecore)
    resolved = rs.get_e_object(URI.create_uri(ECORE_NS_URI + "#//EInt"), True)
    assert resolved is not None
    assert resolved.name == "EInt"  # type: ignore[attr-defined]
