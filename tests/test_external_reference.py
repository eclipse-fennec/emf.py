"""Port of ``tests/ExternalReference.test.ts`` — cross-document URI resolution."""

from __future__ import annotations

from emf import (
    ECORE_NS_URI,
    URI,
    BasicResourceSet,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EOperation,
    EPackage,
    PackageRegistry,
    XMIResource,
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


def test_resolve_nested_operation_via_fragment_path() -> None:
    """Regression for issue #4: ``//Person/leave`` must resolve to the
    operation, not silently stop at the ``Person`` classifier."""
    pkg = EPackage("domain", ns_uri="http://example.com/domain", ns_prefix="domain")
    person = EClass("Person")
    leave = EOperation("leave")
    person.e_operations.add(leave)
    pkg.e_classifiers.add(person)

    rs = BasicResourceSet()
    rs.get_package_registry().set("http://example.com/domain", pkg)

    resolved = rs.get_e_object(URI.create_uri("http://example.com/domain#//Person/leave"), True)
    assert resolved is leave

    # The single-segment case must keep resolving the classifier itself.
    resolved_classifier = rs.get_e_object(
        URI.create_uri("http://example.com/domain#//Person"), True
    )
    assert resolved_classifier is person


def test_resolve_nested_structural_feature_via_fragment_path() -> None:
    pkg = EPackage("domain2", ns_uri="http://example.com/domain2", ns_prefix="domain2")
    person = EClass("Person")
    name = EAttribute("name", EcoreDataTypes.EString)
    person.e_structural_features.add(name)
    pkg.e_classifiers.add(person)

    rs = BasicResourceSet()
    rs.get_package_registry().set("http://example.com/domain2", pkg)

    resolved = rs.get_e_object(
        URI.create_uri("http://example.com/domain2#//Person/name"), True
    )
    assert resolved is name


def test_synthetic_get_uri_fragment_for_nested_operation() -> None:
    """Issue #8: get_uri_fragment must produce a full path for nested elements."""
    pkg = EPackage("domain", ns_uri="http://example.com/domain", ns_prefix="domain")
    person = EClass("Person")
    leave = EOperation("leave")
    person.e_operations.add(leave)
    name_attr = EAttribute("name", EcoreDataTypes.EString)
    person.e_structural_features.add(name_attr)
    pkg.e_classifiers.add(person)

    rs = BasicResourceSet()
    rs.get_package_registry().set("http://example.com/domain", pkg)
    resource = rs.get_resource(URI.create_uri("http://example.com/domain"), False)
    assert resource is not None

    # Classifier fragment
    assert resource.get_uri_fragment(person) == "//Person"
    # Nested operation
    assert resource.get_uri_fragment(leave) == "//Person/leave"
    # Nested structural feature
    assert resource.get_uri_fragment(name_attr) == "//Person/name"
    # Package root
    assert resource.get_uri_fragment(pkg) == "/"


def test_synthetic_uri_fragment_roundtrip() -> None:
    """Issue #8: get_uri_fragment → get_e_object must return the same object."""
    pkg = EPackage("rt", ns_uri="http://example.com/rt", ns_prefix="rt")
    person = EClass("Person")
    leave = EOperation("leave")
    person.e_operations.add(leave)
    salary = EAttribute("salary", EcoreDataTypes.EDouble)
    person.e_structural_features.add(salary)
    pkg.e_classifiers.add(person)

    rs = BasicResourceSet()
    rs.get_package_registry().set("http://example.com/rt", pkg)
    resource = rs.get_resource(URI.create_uri("http://example.com/rt"), False)
    assert resource is not None

    for obj in (pkg, person, leave, salary):
        fragment = resource.get_uri_fragment(obj)
        resolved = resource.get_e_object(fragment)
        assert resolved is obj, f"Round-trip failed for {getattr(obj, 'name', obj)}: {fragment}"


def test_synthetic_get_uri_fragment_for_subpackage() -> None:
    """Subpackage elements should produce multi-segment fragments."""
    root = EPackage("root", ns_uri="http://example.com/root", ns_prefix="root")
    sub = EPackage("sub")
    root.e_subpackages.add(sub)
    cls = EClass("Foo")
    sub.e_classifiers.add(cls)

    rs = BasicResourceSet()
    rs.get_package_registry().set("http://example.com/root", root)
    resource = rs.get_resource(URI.create_uri("http://example.com/root"), False)
    assert resource is not None

    assert resource.get_uri_fragment(sub) == "//sub"
    assert resource.get_uri_fragment(cls) == "//sub/Foo"
    # Round-trip
    assert resource.get_e_object("//sub/Foo") is cls


def test_prefers_real_resource_over_synthetic_wrapper() -> None:
    """Regression for issue #4: a registered package already backed by a real,
    tracked resource must resolve through that resource (whose fragment
    resolution supports full containment traversal) rather than through a
    freshly fabricated ``SyntheticPackageResource``."""
    pkg = EPackage("domain3", ns_uri="http://example.com/domain3", ns_prefix="domain3")
    person = EClass("Person")
    pkg.e_classifiers.add(person)

    rs = BasicResourceSet()
    rs.get_package_registry().set("http://example.com/domain3", pkg)

    real = XMIResource(URI.create_uri("test://domain3.ecore"))
    real.set_resource_set(rs)
    real.get_contents().add(pkg)

    resource = rs.get_resource(URI.create_uri("http://example.com/domain3"), False)
    assert resource is real
