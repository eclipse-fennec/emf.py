"""Port of ``tests/Resource.test.ts`` — Resource and ResourceSet behavior."""

from __future__ import annotations

import pytest

from emf import (
    URI,
    BasicResource,
    BasicResourceSet,
    EAttribute,
    EClass,
    EcoreDataTypes,
    EPackage,
    EReference,
    get_ecore_package,
)


@pytest.fixture
def book() -> dict[str, object]:
    book_class = EClass("Book")
    title_attr = EAttribute("title", EcoreDataTypes.EString)
    book_class.e_structural_features.add(title_attr)
    isbn_attr = EAttribute("isbn", EcoreDataTypes.EString)
    isbn_attr.id = True
    book_class.e_structural_features.add(isbn_attr)

    author_class = EClass("Author")
    author_name = EAttribute("name", EcoreDataTypes.EString)
    author_class.e_structural_features.add(author_name)

    authors_ref = EReference("authors", author_class)
    authors_ref.upper_bound = -1
    authors_ref.containment = True
    book_class.e_structural_features.add(authors_ref)

    pkg = EPackage("book", ns_uri="http://example.com/book", ns_prefix="book")
    pkg.e_classifiers.add(book_class)
    pkg.e_classifiers.add(author_class)
    return {
        "pkg": pkg,
        "Book": book_class,
        "Author": author_class,
        "title": title_attr,
        "isbn": isbn_attr,
        "authors": authors_ref,
    }


def _factory(book: dict[str, object]):  # type: ignore[no-untyped-def]
    pkg = book["pkg"]
    assert isinstance(pkg, EPackage)
    return pkg.e_factory_instance


class TestBasicOperations:
    def test_create_with_uri(self) -> None:
        uri = URI.create_uri("http://example.com/test.json")
        resource = BasicResource(uri)
        assert resource.get_uri() is uri
        assert str(resource.get_uri()) == "http://example.com/test.json"

    def test_manage_contents(self, book: dict[str, object]) -> None:
        resource = BasicResource()
        b = _factory(book).create(book["Book"])  # type: ignore[arg-type]
        assert resource.get_contents().size() == 0
        resource.get_contents().add(b)
        assert resource.get_contents().size() == 1
        assert resource.get_contents().get(0) is b

    def test_track_loaded_state(self) -> None:
        resource = BasicResource()
        assert resource.is_loaded() is False
        resource.load()
        assert resource.is_loaded() is True

    def test_track_modified_state(self) -> None:
        resource = BasicResource()
        assert resource.is_modified() is False
        resource.set_modified(True)
        assert resource.is_modified() is True

    def test_unload(self, book: dict[str, object]) -> None:
        resource = BasicResource()
        resource.get_contents().add(_factory(book).create(book["Book"]))  # type: ignore[arg-type]
        resource.set_modified(True)
        resource.unload()
        assert resource.get_contents().size() == 0
        assert resource.is_loaded() is False
        assert resource.is_modified() is False


class TestURIFragments:
    def test_generate_xpath_fragments(self, book: dict[str, object]) -> None:
        resource = BasicResource()
        factory = _factory(book)
        b = factory.create(book["Book"])  # type: ignore[arg-type]
        a1 = factory.create(book["Author"])  # type: ignore[arg-type]
        a2 = factory.create(book["Author"])  # type: ignore[arg-type]
        resource.get_contents().add(b)
        b.e_get(book["authors"]).add(a1)  # type: ignore[arg-type]
        b.e_get(book["authors"]).add(a2)  # type: ignore[arg-type]
        assert resource.get_uri_fragment(b) == "/0"
        assert resource.get_uri_fragment(a1) == "/0/0"
        assert resource.get_uri_fragment(a2) == "/0/1"

    def test_resolve_xpath_fragments(self, book: dict[str, object]) -> None:
        resource = BasicResource()
        factory = _factory(book)
        b = factory.create(book["Book"])  # type: ignore[arg-type]
        a = factory.create(book["Author"])  # type: ignore[arg-type]
        resource.get_contents().add(b)
        b.e_get(book["authors"]).add(a)  # type: ignore[arg-type]
        assert resource.get_e_object("/0") is b
        assert resource.get_e_object("/0/0") is a

    def test_null_for_invalid_fragments(self) -> None:
        resource = BasicResource()
        assert resource.get_e_object("/99") is None
        assert resource.get_e_object("/0/99") is None

    def test_lookup_by_id_attribute(self, book: dict[str, object]) -> None:
        resource = BasicResource()
        b = _factory(book).create(book["Book"])  # type: ignore[arg-type]
        b.e_set(book["isbn"], "978-0123456789")  # type: ignore[arg-type]
        resource.get_contents().add(b)
        assert resource.get_e_object("978-0123456789") is b

    def test_resolve_double_slash_name_fragments(self, book: dict[str, object]) -> None:
        get_ecore_package()
        resource = BasicResource()
        resource.get_contents().add(book["pkg"])  # type: ignore[arg-type]
        assert resource.get_e_object("//Book") is book["Book"]
        assert resource.get_e_object("//Author") is book["Author"]
        assert resource.get_e_object("//NonExistent") is None

    def test_resolve_single_slash_name_fallback(self, book: dict[str, object]) -> None:
        get_ecore_package()
        resource = BasicResource()
        resource.get_contents().add(book["pkg"])  # type: ignore[arg-type]
        assert resource.get_e_object("/Book") is book["Book"]


class TestGetAllContents:
    def test_iterate_over_all_objects(self, book: dict[str, object]) -> None:
        resource = BasicResource()
        factory = _factory(book)
        b1 = factory.create(book["Book"])  # type: ignore[arg-type]
        b2 = factory.create(book["Book"])  # type: ignore[arg-type]
        a1 = factory.create(book["Author"])  # type: ignore[arg-type]
        a2 = factory.create(book["Author"])  # type: ignore[arg-type]
        resource.get_contents().add(b1)
        resource.get_contents().add(b2)
        b1.e_get(book["authors"]).add(a1)  # type: ignore[arg-type]
        b2.e_get(book["authors"]).add(a2)  # type: ignore[arg-type]
        all_contents = list(resource.get_all_contents())
        assert len(all_contents) == 4
        assert {id(x) for x in (b1, b2, a1, a2)} <= {id(x) for x in all_contents}


class TestErrorsAndWarnings:
    def test_track_errors(self) -> None:
        resource = BasicResource()
        assert len(resource.get_errors()) == 0
        resource.get_errors().append({"message": "Test error"})
        assert resource.get_errors()[0]["message"] == "Test error"

    def test_track_warnings(self) -> None:
        resource = BasicResource()
        resource.get_warnings().append({"message": "Test warning"})
        assert resource.get_warnings()[0]["message"] == "Test warning"

    def test_clear_errors_on_save(self) -> None:
        resource = BasicResource()
        resource.get_errors().append({"message": "Old error"})
        resource.save()
        assert len(resource.get_errors()) == 0


class TestResourceSet:
    def test_create_resources(self) -> None:
        rs = BasicResourceSet()
        uri = URI.create_uri("test://example.json")
        resource = rs.create_resource(uri)
        assert resource.get_uri() is uri
        assert resource in rs.get_resources()

    def test_retrieve_existing_resources(self) -> None:
        rs = BasicResourceSet()
        uri = URI.create_uri("test://example.json")
        r1 = rs.create_resource(uri)
        assert rs.get_resource(uri, False) is r1

    def test_null_for_non_existing(self) -> None:
        rs = BasicResourceSet()
        assert rs.get_resource(URI.create_uri("test://nope.json"), False) is None

    def test_manage_package_registry(self, book: dict[str, object]) -> None:
        rs = BasicResourceSet()
        pkg = book["pkg"]
        assert isinstance(pkg, EPackage)
        rs.get_package_registry().set(pkg.ns_uri, pkg)  # type: ignore[arg-type]
        assert rs.get_package_registry().get_e_package(pkg.ns_uri) is pkg  # type: ignore[arg-type]

    def test_get_eobject_by_uri_with_fragment(self, book: dict[str, object]) -> None:
        rs = BasicResourceSet()
        pkg = book["pkg"]
        assert isinstance(pkg, EPackage)
        rs.get_package_registry().set(pkg.ns_uri, pkg)  # type: ignore[arg-type]
        resource = rs.create_resource(URI.create_uri("test://example.json"))
        b = pkg.e_factory_instance.create(book["Book"])  # type: ignore[arg-type]
        resource.get_contents().add(b)
        found = rs.get_e_object(URI.create_uri("test://example.json#/0"), False)
        assert found is b


class TestSaveAndLoad:
    def test_save_without_errors(self, book: dict[str, object]) -> None:
        resource = BasicResource(URI.create_uri("test://save.json"))
        b = _factory(book).create(book["Book"])  # type: ignore[arg-type]
        b.e_set(book["title"], "1984")  # type: ignore[arg-type]
        resource.get_contents().add(b)
        resource.save()
        assert resource.is_modified() is False

    def test_load_without_errors(self) -> None:
        resource = BasicResource(URI.create_uri("test://load.json"))
        resource.load()
        assert resource.is_loaded() is True
