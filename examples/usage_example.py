"""EMFPy usage example — registry lookup, reflective access, XMI round-trip.

Run with: ``python examples/usage_example.py``
"""

from __future__ import annotations

from emf import (
    URI,
    BasicResourceSet,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EPackage,
    PackageRegistry,
    XMIResource,
)


def build_and_register() -> EPackage:
    pkg = EPackage("example", ns_uri="http://example.com/mymodel", ns_prefix="ex")
    person = EClass("Person")
    person.e_structural_features.add(EAttribute("name", EcoreDataTypes.EString))
    person.e_structural_features.add(EAttribute("age", EcoreDataTypes.EInt))
    pkg.e_classifiers.add(person)
    PackageRegistry.INSTANCE.register_package(pkg)
    return pkg


def main() -> None:
    print("=== EMFPy Usage Example ===\n")
    build_and_register()

    # Look the package up by namespace URI (as a client would).
    pkg = PackageRegistry.INSTANCE.get_e_package("http://example.com/mymodel")
    assert pkg is not None
    person_cls = pkg.get_e_classifier("Person")
    assert isinstance(person_cls, EClass)

    # Create + set values reflectively.
    person = pkg.e_factory_instance.create(person_cls)
    name_f = person_cls.get_e_structural_feature("name")
    age_f = person_cls.get_e_structural_feature("age")
    person.e_set(name_f, "John Doe")
    person.e_set(age_f, 42)
    print(f"Created Person: name={person.e_get(name_f)}, age={person.e_get(age_f)}\n")

    # XMI round-trip.
    rs = BasicResourceSet()
    rs.get_package_registry().set("http://example.com/mymodel", pkg)
    resource = XMIResource(URI.create_uri("example://person.xmi"))
    resource.set_resource_set(rs)
    resource.get_contents().add(person)

    xmi = resource.save_to_string()
    print("Serialized XMI:")
    print(xmi)

    loaded = XMIResource(URI.create_uri("example://person.xmi"))
    loaded.set_resource_set(rs)
    loaded.load_from_string(xmi)
    reloaded = loaded.get_contents().get(0)
    print(f"Reloaded: name={reloaded.e_get(name_f)}, age={reloaded.e_get(age_f)}")
    print("\n[ok] Usage example completed!")


if __name__ == "__main__":
    main()
