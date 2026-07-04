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


def test_is_override_of_checks_parameter_types() -> None:
    """Issue #6: is_override_of must check parameter type conformance."""
    from emf.ecore.operation import EParameter

    pkg = EPackage("test", ns_uri="http://example.com/test", ns_prefix="test")
    base = EClass("Base")
    derived = EClass("Derived")
    derived.e_super_types.append(base)
    pkg.e_classifiers.add(base)
    pkg.e_classifiers.add(derived)

    op_base = EOperation("doWork")
    p1 = EParameter("arg", EcoreDataTypes.EString)
    op_base.e_parameters.add(p1)
    base.e_operations.add(op_base)

    # Same name, same param type → override
    op_same = EOperation("doWork")
    p2 = EParameter("arg", EcoreDataTypes.EString)
    op_same.e_parameters.add(p2)
    derived.e_operations.add(op_same)
    assert op_same.is_override_of(op_base) is True

    # Same name, different param type → NOT an override
    derived.e_operations.remove(op_same)
    op_diff = EOperation("doWork")
    p3 = EParameter("arg", EcoreDataTypes.EInt)
    op_diff.e_parameters.add(p3)
    derived.e_operations.add(op_diff)
    assert op_diff.is_override_of(op_base) is False


def test_operation_set_replaces_inverse() -> None:
    """Issue #7: list.set() must update e_containing_class on both old and new."""
    cls = EClass("Foo")
    op_old = EOperation("old")
    op_new = EOperation("new")

    cls.e_operations.add(op_old)
    assert op_old.e_containing_class is cls

    cls.e_operations.set(0, op_new)
    assert op_old.e_containing_class is None
    assert op_new.e_containing_class is cls


def test_structural_feature_set_replaces_inverse() -> None:
    """Issue #7: list.set() must update e_containing_class on both old and new."""
    cls = EClass("Foo")
    attr_old = EAttribute("old", EcoreDataTypes.EString)
    attr_new = EAttribute("new", EcoreDataTypes.EInt)

    cls.e_structural_features.add(attr_old)
    assert attr_old.e_containing_class is cls

    cls.e_structural_features.set(0, attr_new)
    assert attr_old.e_containing_class is None
    assert attr_new.e_containing_class is cls


def test_classifier_set_replaces_package_inverse() -> None:
    """Issue #7: e_classifiers.set() must update e_package on both old and new."""
    pkg = EPackage("test", ns_uri="http://example.com/test", ns_prefix="test")
    cls_old = EClass("Old")
    cls_new = EClass("New")

    pkg.e_classifiers.add(cls_old)
    assert cls_old.e_package is pkg

    pkg.e_classifiers.set(0, cls_new)
    assert cls_old.e_package is None
    assert cls_new.e_package is pkg


def test_get_e_operation_by_name() -> None:
    """Issue #9: EClass.get_e_operation() lookup."""
    base = EClass("Base")
    derived = EClass("Derived")
    derived.e_super_types.append(base)

    greet = EOperation("greet")
    base.e_operations.add(greet)
    work = EOperation("work")
    derived.e_operations.add(work)

    assert base.get_e_operation("greet") is greet
    assert base.get_e_operation("work") is None
    # Inherited lookup
    assert derived.get_e_operation("greet") is greet
    assert derived.get_e_operation("work") is work
    assert derived.get_e_operation("missing") is None
