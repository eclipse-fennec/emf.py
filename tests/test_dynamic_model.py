"""Phase 1 — Dynamic EMF: build a metamodel, instantiate, reflect, navigate.

Mirrors the intent of the TS ``DynamicModel.test.ts`` / ``Factory.test.ts``
conformance suite (a faithful pytest port follows via emfpy-test-porter).
"""

from __future__ import annotations

import pytest

from emf import (
    EAttribute,
    EClass,
    EcoreDataTypes,
    EObject,
    EOperation,
    EPackage,
    EReference,
)


@pytest.fixture
def library_model() -> dict[str, object]:
    """A small Library/Book/Writer metamodel built programmatically."""
    pkg = EPackage("library", ns_uri="http://example.com/library", ns_prefix="lib")

    book = EClass("Book")
    writer = EClass("Writer")
    library = EClass("Library")

    title = EAttribute("title", EcoreDataTypes.EString)
    pages = EAttribute("pages", EcoreDataTypes.EInt)
    book.e_structural_features.add(title)
    book.e_structural_features.add(pages)

    name = EAttribute("name", EcoreDataTypes.EString)
    writer.e_structural_features.add(name)

    # Library -1--*-> Book (containment)
    books = EReference("books", book)
    books.containment = True
    books.upper_bound = -1
    library.e_structural_features.add(books)

    # Book *--1-> Writer with opposite Writer.books
    author = EReference("author", writer)
    author.upper_bound = 1
    writer_books = EReference("books", book)
    writer_books.upper_bound = -1
    author.e_opposite = writer_books
    writer_books.e_opposite = author
    book.e_structural_features.add(author)
    writer.e_structural_features.add(writer_books)

    for classifier in (book, writer, library):
        pkg.e_classifiers.add(classifier)

    return {
        "pkg": pkg,
        "Book": book,
        "Writer": writer,
        "Library": library,
        "title": title,
        "pages": pages,
        "books": books,
        "author": author,
    }


def test_package_wires_classifiers(library_model: dict[str, object]) -> None:
    pkg = library_model["pkg"]
    assert isinstance(pkg, EPackage)
    assert pkg.get_e_classifier("Book") is library_model["Book"]
    book = library_model["Book"]
    assert isinstance(book, EClass)
    assert book.e_package is pkg


def test_feature_ids_and_containing_class(library_model: dict[str, object]) -> None:
    book = library_model["Book"]
    title = library_model["title"]
    assert isinstance(book, EClass)
    assert isinstance(title, EAttribute)
    assert title.e_containing_class is book
    assert title.feature_id == 0
    assert book.get_e_structural_feature("title") is title
    assert book.get_e_structural_feature(0) is title
    assert book.feature_count == 3  # title, pages, author


def test_factory_creates_instances(library_model: dict[str, object]) -> None:
    book = library_model["Book"]
    pkg = library_model["pkg"]
    assert isinstance(book, EClass)
    assert isinstance(pkg, EPackage)
    instance = pkg.e_factory_instance.create(book)
    assert isinstance(instance, EObject)
    assert instance.e_class() is book


def test_reflective_attribute_access(library_model: dict[str, object]) -> None:
    book = library_model["Book"]
    title = library_model["title"]
    pages = library_model["pages"]
    pkg = library_model["pkg"]
    assert isinstance(book, EClass) and isinstance(pkg, EPackage)
    assert isinstance(title, EAttribute) and isinstance(pages, EAttribute)

    obj = pkg.e_factory_instance.create(book)
    assert obj.e_get(title) is None  # EString default
    assert obj.e_get(pages) == 0  # EInt default
    assert obj.e_is_set(title) is False

    obj.e_set(title, "1984")
    assert obj.e_get(title) == "1984"
    assert obj.e_is_set(title) is True

    obj.e_unset(title)
    assert obj.e_get(title) is None
    assert obj.e_is_set(title) is False


def test_containment_and_navigation(library_model: dict[str, object]) -> None:
    pkg = library_model["pkg"]
    library = library_model["Library"]
    book = library_model["Book"]
    books = library_model["books"]
    assert isinstance(pkg, EPackage) and isinstance(library, EClass)
    assert isinstance(book, EClass) and isinstance(books, EReference)

    factory = pkg.e_factory_instance
    lib = factory.create(library)
    b1 = factory.create(book)
    b2 = factory.create(book)

    lib_books = lib.e_get(books)
    lib_books.add(b1)
    lib_books.add(b2)

    assert b1.e_container() is lib
    assert b1.e_containment_feature() is books
    assert list(lib.e_contents()) == [b1, b2]
    assert b1 in list(lib.e_all_contents())


def test_containment_move_reparents(library_model: dict[str, object]) -> None:
    pkg = library_model["pkg"]
    library = library_model["Library"]
    book = library_model["Book"]
    books = library_model["books"]
    assert isinstance(pkg, EPackage) and isinstance(library, EClass)
    assert isinstance(book, EClass) and isinstance(books, EReference)

    factory = pkg.e_factory_instance
    lib1 = factory.create(library)
    lib2 = factory.create(library)
    b = factory.create(book)

    lib1.e_get(books).add(b)
    assert b.e_container() is lib1

    # Adding to a new containment list removes it from the old container.
    lib2.e_get(books).add(b)
    assert b.e_container() is lib2
    assert list(lib1.e_get(books)) == []


def test_operation_containing_class_and_override() -> None:
    pkg = EPackage("staff", ns_uri="http://example.com/staff", ns_prefix="staff")
    person = EClass("Person")
    student = EClass("Student")
    student.e_super_types.append(person)
    for classifier in (person, student):
        pkg.e_classifiers.add(classifier)

    leave = EOperation("leave")
    person.e_operations.add(leave)
    assert leave.e_containing_class is person

    leave_override = EOperation("leave")
    student.e_operations.add(leave_override)
    assert leave_override.e_containing_class is student
    assert leave_override.is_override_of(leave) is True
    assert leave.is_override_of(leave_override) is False

    person.e_operations.remove(leave)
    assert leave.e_containing_class is None
