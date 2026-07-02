"""EMFPy runtime example — Dynamic EMF in Python.

Demonstrates:
1. Building a metamodel programmatically (no code generation)
2. Creating instances with the factory
3. The reflective API (e_get / e_set / e_is_set / e_unset)
4. Containment navigation
5. JSON serialization + fragment / ID lookup

Run with: ``python examples/runtime_example.py``
"""

from __future__ import annotations

from typing import Any

from emf import (
    URI,
    BasicResourceSet,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EPackage,
    EReference,
    JSONResource,
)


def build_library_metamodel() -> dict[str, Any]:
    print("=== Building Library Metamodel ===\n")
    pkg = EPackage("library", ns_uri="http://example.com/library", ns_prefix="lib")

    library = EClass("Library")
    book = EClass("Book")
    writer = EClass("Writer")

    library.e_structural_features.add(_required(EAttribute("name", EcoreDataTypes.EString)))

    title = _required(EAttribute("title", EcoreDataTypes.EString))
    pages = EAttribute("pages", EcoreDataTypes.EInt)
    isbn = EAttribute("isbn", EcoreDataTypes.EString)
    isbn.id = True
    book.e_structural_features.add(title)
    book.e_structural_features.add(pages)
    book.e_structural_features.add(isbn)

    writer.e_structural_features.add(_required(EAttribute("name", EcoreDataTypes.EString)))

    books_ref = EReference("books", book)
    books_ref.containment = True
    books_ref.upper_bound = -1
    library.e_structural_features.add(books_ref)

    writers_ref = EReference("writers", writer)
    writers_ref.containment = True
    writers_ref.upper_bound = -1
    library.e_structural_features.add(writers_ref)

    book.e_structural_features.add(EReference("author", writer))

    for classifier in (library, book, writer):
        pkg.e_classifiers.add(classifier)

    print(f"Package: {pkg.name}")
    print(f"  URI: {pkg.ns_uri}")
    print(f"  Classifiers: {', '.join(c.name or '' for c in pkg.e_classifiers)}\n")
    return {"pkg": pkg, "Library": library, "Book": book, "Writer": writer}


def _required(attr: EAttribute) -> EAttribute:
    attr.lower_bound = 1
    return attr


def create_instances(meta: dict[str, Any]) -> Any:
    print("=== Creating Instances ===\n")
    pkg: EPackage = meta["pkg"]
    library_cls: EClass = meta["Library"]
    book_cls: EClass = meta["Book"]
    writer_cls: EClass = meta["Writer"]
    factory = pkg.e_factory_instance

    library = factory.create(library_cls)
    library.e_set(library_cls.get_e_structural_feature("name"), "City Library")

    orwell = factory.create(writer_cls)
    orwell.e_set(writer_cls.get_e_structural_feature("name"), "George Orwell")
    huxley = factory.create(writer_cls)
    huxley.e_set(writer_cls.get_e_structural_feature("name"), "Aldous Huxley")

    book1 = factory.create(book_cls)
    book1.e_set(book_cls.get_e_structural_feature("title"), "1984")
    book1.e_set(book_cls.get_e_structural_feature("pages"), 328)
    book1.e_set(book_cls.get_e_structural_feature("isbn"), "978-0451524935")
    book1.e_set(book_cls.get_e_structural_feature("author"), orwell)

    book2 = factory.create(book_cls)
    book2.e_set(book_cls.get_e_structural_feature("title"), "Brave New World")
    book2.e_set(book_cls.get_e_structural_feature("pages"), 268)
    book2.e_set(book_cls.get_e_structural_feature("isbn"), "978-0060850524")
    book2.e_set(book_cls.get_e_structural_feature("author"), huxley)

    library.e_get(library_cls.get_e_structural_feature("books")).add_all([book1, book2])
    library.e_get(library_cls.get_e_structural_feature("writers")).add_all([orwell, huxley])

    print(f"Library: {library.e_get(library_cls.get_e_structural_feature('name'))}")
    print(f"  Books: {len(library.e_get(library_cls.get_e_structural_feature('books')))}")
    print(f"  Writers: {len(library.e_get(library_cls.get_e_structural_feature('writers')))}\n")
    return library


def demonstrate_reflective_api(library: Any, meta: dict[str, Any]) -> None:
    print("=== Reflective API ===\n")
    library_cls: EClass = meta["Library"]
    book_cls: EClass = meta["Book"]

    print("Books in library:")
    for book in library.e_get(library_cls.get_e_structural_feature("books")):
        title = book.e_get(book_cls.get_e_structural_feature("title"))
        pages = book.e_get(book_cls.get_e_structural_feature("pages"))
        author = book.e_get(book_cls.get_e_structural_feature("author"))
        author_name = (
            author.e_get(author.e_class().get_e_structural_feature("name"))
            if author is not None
            else "Unknown"
        )
        print(f'  - "{title}" by {author_name} ({pages} pages)')

    first = library.e_get(library_cls.get_e_structural_feature("books")).get(0)
    pages_f = book_cls.get_e_structural_feature("pages")
    print(f"\n  pages is set: {first.e_is_set(pages_f)}")
    first.e_unset(pages_f)
    print(f"  after e_unset → is set: {first.e_is_set(pages_f)}, value: {first.e_get(pages_f)}\n")


def demonstrate_containment(library: Any) -> None:
    print("=== Containment Navigation ===\n")
    print(f"Direct contents: {len(library.e_contents())} items")
    print(f"All descendants: {len(list(library.e_all_contents()))} items\n")


def demonstrate_serialization(library: Any, meta: dict[str, Any]) -> None:
    print("=== Resource and JSON Serialization ===\n")
    pkg: EPackage = meta["pkg"]
    rs = BasicResourceSet()
    rs.get_package_registry().set(pkg.ns_uri, pkg)
    resource = JSONResource(URI.create_uri("library://my-library.json"))
    resource.set_resource_set(rs)
    resource.get_contents().add(library)

    json_text = resource.save_to_string()
    print(json_text)

    fragment = resource.get_uri_fragment(library)
    print(f"\nLibrary fragment: {fragment}")
    print(f"  round-trip same object: {resource.get_e_object(fragment) is library}")


def main() -> None:
    print("=== EMFPy Runtime Example — Dynamic EMF in Python ===\n")
    meta = build_library_metamodel()
    library = create_instances(meta)
    demonstrate_reflective_api(library, meta)
    demonstrate_containment(library)
    demonstrate_serialization(library, meta)
    print("\n[ok] All examples completed successfully!")


if __name__ == "__main__":
    main()
