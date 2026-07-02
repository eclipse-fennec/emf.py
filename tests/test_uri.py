"""Port of ``tests/URI.test.ts`` (adapted from EMF's URITest.java)."""

from __future__ import annotations

import pytest

from emf import URI

ABSOLUTE_URLS = [
    "file:/", "file:/bar", "file:/bar/", "file:/bar/baz", "file:/bar/baz/",
    "file:/c:", "file:/c:/", "file:/c:/bar", "file:/c:/bar/", "file:/c:/bar/baz",
    "file:/c:/bar/baz/", "file://foo", "file://foo/", "file://foo/bar",
    "file://foo/bar/", "file://foo/bar/baz", "file://foo/bar/baz/", "file://foo/c:",
    "file://foo/c:/", "file://foo/c:/bar", "file://foo/c:/bar/", "file://foo/c:/bar/baz",
    "file://foo/c:/bar/baz/",
]

RELATIVE_URLS = [
    "", "nif", "nif/", "nif/phi", "nif/phi/", "/", "/nif", "/nif/", "/nif/phi",
    "/nif/phi/", "/d:", "/d:/nif", "/d:/nif/", "/d:/nif/phi", "/d:/nif/phi/",
    "//sig", "//sig/", "//sig/nif", "//sig/nif/", "//sig/nif/phi", "//sig/nif/phi/",
    "//sig/d:", "//sig/d:/", "//sig/d:/nif", "//sig/d:/nif/", "//sig/d:/nif/phi",
    "//sig/d:/nif/phi/",
]

BASE_URI = "http://a/b/c/d;p?q"

UNRESOLVED_URIS = [
    "g:h", "g", "./g", "g/", "/g", "//g", "?y", "g?y", "#s", "g#s", "g?y#s", ";x",
    "g;x", "g;x?y#s", ".", "./", "..", "../", "../g", "../..", "../../", "../../g",
    "", "/./g", "/../g", "g.", ".g", "g..", "..g", "./../g", "./g/.", "g/./h",
    "g/../h", "g;x=1/./y", "g;x=1/../y", "g?y/./x", "g?y/../x", "g#s/./x",
    "g#s/../x", "http:g",
]

RESOLVED_URIS = [
    "g:h", "http://a/b/c/g", "http://a/b/c/g", "http://a/b/c/g/", "http://a/g",
    "http://g", "http://a/b/c/?y", "http://a/b/c/g?y", "http://a/b/c/d;p?q#s",
    "http://a/b/c/g#s", "http://a/b/c/g?y#s", "http://a/b/c/;x", "http://a/b/c/g;x",
    "http://a/b/c/g;x?y#s", "http://a/b/c/", "http://a/b/c/", "http://a/b/",
    "http://a/b/", "http://a/b/g", "http://a/", "http://a/", "http://a/g",
    "http://a/b/c/d;p?q", "http://a/./g", "http://a/../g", "http://a/b/c/g.",
    "http://a/b/c/.g", "http://a/b/c/g..", "http://a/b/c/..g", "http://a/b/g",
    "http://a/b/c/g/", "http://a/b/c/g/h", "http://a/b/c/h", "http://a/b/c/g;x=1/y",
    "http://a/b/c/y", "http://a/b/c/g?y/./x", "http://a/b/c/g?y/../x",
    "http://a/b/c/g#s/./x", "http://a/b/c/g#s/../x", "http:g",
]


class TestParse:
    @pytest.mark.parametrize("s", ABSOLUTE_URLS)
    def test_absolute_roundtrip(self, s: str) -> None:
        assert str(URI.create_uri(s)) == s

    @pytest.mark.parametrize("s", RELATIVE_URLS)
    def test_relative_roundtrip(self, s: str) -> None:
        assert str(URI.create_uri(s)) == s

    @pytest.mark.parametrize("query", ["", "?q=huh"])
    def test_queries(self, query: str) -> None:
        s = "http://example.com/path" + query
        assert str(URI.create_uri(s)) == s

    @pytest.mark.parametrize("frag", ["", "#toc", "#/a/b/c/d/e/f/g/h/i/j/k/l/m/n/o/p"])
    def test_fragments(self, frag: str) -> None:
        s = "http://example.com/path" + frag
        assert str(URI.create_uri(s)) == s


class TestResolve:
    def test_resolve_table(self) -> None:
        base = URI.create_uri(BASE_URI)
        for unresolved, expected in zip(UNRESOLVED_URIS, RESOLVED_URIS, strict=True):
            assert str(URI.create_uri(unresolved).resolve(base)) == expected

    def test_absolute_uri(self) -> None:
        base = URI.create_uri("http://example.com/base/path")
        absolute = URI.create_uri("http://other.com/absolute")
        assert str(absolute.resolve(base)) == "http://other.com/absolute"


class TestDeresolve:
    def test_deresolve_roundtrip(self) -> None:
        base = URI.create_uri(BASE_URI)
        for resolved in RESOLVED_URIS:
            uri = URI.create_uri(resolved)
            reresolved = uri.deresolve(base).resolve(base)
            assert str(reresolved) == resolved


class TestPredicatesAndOps:
    def test_hierarchical(self) -> None:
        assert URI.create_uri("http://example.com/path").is_hierarchical() is True
        assert URI.create_uri("mailto:user@example.com").is_hierarchical() is False

    def test_file_extension(self) -> None:
        assert URI.create_uri("http://example.com/file.txt").file_extension() == "txt"
        assert URI.create_uri("http://example.com/file").file_extension() is None
        assert URI.create_uri("http://example.com/file.tar.gz").file_extension() == "gz"

    def test_append_segment(self) -> None:
        assert (
            str(URI.create_uri("http://example.com/base").append_segment("newSegment"))
            == "http://example.com/base/newSegment"
        )
        assert (
            str(URI.create_uri("http://example.com").append_segment("segment"))
            == "http://example.com/segment"
        )

    def test_trim(self) -> None:
        assert (
            str(URI.create_uri("http://example.com/a/b/c").trim_segments(1))
            == "http://example.com/a/b"
        )
        assert (
            str(URI.create_uri("http://example.com/path?query=value").trim_query())
            == "http://example.com/path"
        )
        assert (
            str(URI.create_uri("http://example.com/path#fragment").trim_fragment())
            == "http://example.com/path"
        )

    def test_platform(self) -> None:
        assert URI.create_uri("platform:/resource/project/file.txt").is_platform_resource()
        assert URI.create_uri("platform:/plugin/org.example/file.txt").is_platform_plugin()
        http = URI.create_uri("http://example.com/file.txt")
        assert http.is_platform_resource() is False
        assert http.is_platform_plugin() is False

    def test_archive(self) -> None:
        assert URI.create_uri("archive:file:/path/to/file.zip!/entry.txt").is_archive()
        assert URI.create_uri("http://example.com/file.txt").is_archive() is False

    def test_user_info(self) -> None:
        uri = URI.create_uri("http://user:password@www.example.org:8080")
        assert uri.host() == "www.example.org"
        assert uri.port() == "8080"
        assert uri.user_info() == "user:password"
        assert URI.create_uri("http://www.example.org").user_info() is None

    def test_fragment_append_trim(self) -> None:
        base = "https://download.eclipse.org/tools/emf/scripts/home.php"
        uri = URI.create_uri(base)
        with_frag1 = uri.append_fragment("top")
        assert str(with_frag1) == base + "#top"
        with_frag2 = with_frag1.trim_fragment().append_fragment("quicknav")
        assert str(with_frag2) == base + "#quicknav"
        assert str(with_frag2.trim_fragment()) == base

    def test_create_file_uri(self) -> None:
        uri = URI.create_file_uri("/home/user/file.txt")
        assert uri.is_file() is True
        assert uri.scheme() == "file"

    def test_create_platform_resource_uri(self) -> None:
        uri = URI.create_platform_resource_uri("/project/file.txt", True)
        assert uri.is_platform_resource() is True
        assert "platform:/resource/" in str(uri)
