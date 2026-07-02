"""URI — an immutable Uniform Resource Identifier reference.

Mirrors ``src/URI.ts`` (itself adapted from EMF's ``URI``). Accessors are methods
(``scheme()``, ``path()`` …) to stay close to the EMF API; ``resolve``/``deresolve``
follow RFC 3986 with EMF's modifications. Instances are hashable/comparable by
their string form so they can key the URI converter map.
"""

from __future__ import annotations


class URI:
    """An immutable URI reference."""

    __slots__ = ("_scheme", "_authority", "_path", "_query", "_fragment")

    def __init__(
        self,
        scheme: str | None,
        authority: str | None,
        path: str | None,
        query: str | None,
        fragment: str | None,
    ) -> None:
        self._scheme = scheme
        self._authority = authority
        self._path = path
        self._query = query
        self._fragment = fragment

    # ----- factories -------------------------------------------------------

    @staticmethod
    def create_uri(uri_string: str) -> URI:
        if not uri_string:
            return URI(None, None, "", None, None)

        scheme: str | None = None
        authority: str | None = None
        path: str | None = None
        query: str | None = None
        fragment: str | None = None

        hash_index = uri_string.find("#")
        if hash_index >= 0:
            fragment = uri_string[hash_index + 1 :]
            uri_string = uri_string[:hash_index]

        question_index = uri_string.find("?")
        if question_index >= 0:
            query = uri_string[question_index + 1 :]
            uri_string = uri_string[:question_index]

        i = 0
        colon_index = uri_string.find(":")
        if colon_index > 0:
            is_scheme = "/" not in uri_string[:colon_index]
            if is_scheme:
                scheme = uri_string[:colon_index]
                i = colon_index + 1

        if uri_string.startswith("//", i):
            authority_start = i + 2
            authority_end = authority_start
            while authority_end < len(uri_string) and uri_string[authority_end] != "/":
                authority_end += 1
            authority = uri_string[authority_start:authority_end]
            i = authority_end

        if i < len(uri_string):
            path = uri_string[i:]
        elif authority is not None:
            path = ""

        return URI(scheme, authority, path, query, fragment)

    @staticmethod
    def create_file_uri(path: str) -> URI:
        return URI("file", None, path, None, None)

    @staticmethod
    def create_platform_resource_uri(path: str, encode: bool = True) -> URI:
        return URI("platform", None, "/resource" + path, None, None)

    # ----- accessors -------------------------------------------------------

    def scheme(self) -> str | None:
        return self._scheme

    def authority(self) -> str | None:
        return self._authority

    def path(self) -> str | None:
        return self._path

    def query(self) -> str | None:
        return self._query

    def fragment(self) -> str | None:
        return self._fragment

    def host(self) -> str | None:
        if not self._authority:
            return None
        auth = self._authority
        at = auth.find("@")
        if at >= 0:
            auth = auth[at + 1 :]
        colon = auth.rfind(":")
        if colon >= 0:
            auth = auth[:colon]
        return auth

    def port(self) -> str | None:
        if not self._authority:
            return None
        auth = self._authority
        at = auth.find("@")
        if at >= 0:
            auth = auth[at + 1 :]
        colon = auth.rfind(":")
        if colon >= 0:
            return auth[colon + 1 :]
        return None

    def user_info(self) -> str | None:
        if not self._authority:
            return None
        at = self._authority.find("@")
        if at >= 0:
            return self._authority[:at]
        return None

    def file_extension(self) -> str | None:
        if not self._path:
            return None
        last_dot = self._path.rfind(".")
        last_slash = self._path.rfind("/")
        if last_dot > last_slash and last_dot > 0:
            return self._path[last_dot + 1 :]
        return None

    # ----- derivations -----------------------------------------------------

    def append_fragment(self, fragment: str) -> URI:
        return URI(self._scheme, self._authority, self._path, self._query, fragment)

    def append_segment(self, segment: str) -> URI:
        new_path = self._path or ""
        if not new_path and self._authority:
            new_path = "/"
        if new_path and not new_path.endswith("/"):
            new_path += "/"
        new_path += segment
        return URI(self._scheme, self._authority, new_path, self._query, self._fragment)

    def trim_segments(self, count: int) -> URI:
        if not self._path or count <= 0:
            return self
        segments = [s for s in self._path.split("/") if s]
        new_segments = segments[: max(0, len(segments) - count)]
        new_path = "/" if self._path.startswith("/") else ""
        new_path += "/".join(new_segments)
        if self._path.endswith("/") and new_path:
            new_path += "/"
        return URI(self._scheme, self._authority, new_path, self._query, self._fragment)

    def trim_query(self) -> URI:
        return URI(self._scheme, self._authority, self._path, None, self._fragment)

    def trim_fragment(self) -> URI:
        return URI(self._scheme, self._authority, self._path, self._query, None)

    def resolve(self, base: URI) -> URI:
        if self._scheme is not None:
            return self
        scheme = base._scheme
        authority = self._authority
        path = self._path
        query = self._query

        if authority is not None:
            path = self._remove_dot_segments(path or "")
        else:
            authority = base._authority
            if not path:
                if self._query is not None:
                    path = base._path
                    if path:
                        last_slash = path.rfind("/")
                        if last_slash >= 0:
                            path = path[: last_slash + 1]
                else:
                    path = base._path
                query = self._query if self._query is not None else base._query
            elif path.startswith("/"):
                pass
            else:
                path = self._merge_paths(base._path, path)
                path = self._remove_dot_segments(path)

        return URI(scheme, authority, path, query, self._fragment)

    def deresolve(self, base: URI) -> URI:
        if self._scheme != base._scheme:
            return self
        if (self._authority is None) != (base._authority is None):
            return self
        if (
            self._authority is not None
            and base._authority is not None
            and self._authority != base._authority
        ):
            return URI(None, self._authority, self._path, self._query, self._fragment)

        this_path = self._path or ""
        base_path = base._path or ""

        if this_path == base_path:
            if self._query == base._query:
                return URI(None, None, None, None, self._fragment)
            return URI(None, None, "", self._query, self._fragment)

        this_segments = this_path.split("/")
        base_segments = base_path.split("/")

        common_length = 0
        min_length = min(len(this_segments), len(base_segments))
        for i in range(min_length - 1):
            if this_segments[i] == base_segments[i]:
                common_length += 1
            else:
                break

        up_count = len(base_segments) - common_length - 1
        contains_dots = (
            "/./" in this_path
            or "/../" in this_path
            or this_path.endswith("/.")
            or this_path.endswith("/..")
        )
        if this_path.startswith("/") and (up_count >= 3 or (contains_dots and up_count > 0)):
            return URI(None, None, this_path, self._query, self._fragment)

        relative_segments: list[str] = [".."] * up_count
        relative_segments.extend(this_segments[common_length:])
        relative_path = "/".join(relative_segments)
        if relative_path == "" and this_path.endswith("/"):
            relative_path = "./"
        return URI(None, None, relative_path, self._query, self._fragment)

    def _merge_paths(self, base_path: str | None, relative_path: str) -> str:
        if not base_path:
            return "/" + relative_path
        last_slash = base_path.rfind("/")
        if last_slash >= 0:
            return base_path[: last_slash + 1] + relative_path
        return relative_path

    def _remove_dot_segments(self, path: str) -> str:
        output: list[str] = []
        segments = path.split("/")
        has_trailing_dot = bool(segments) and segments[-1] in (".", "..")
        for i, segment in enumerate(segments):
            if segment == "..":
                if output and output[-1] != "":
                    output.pop()
            elif segment != "." and not (segment == "" and 0 < i < len(segments) - 1):
                output.append(segment)
        if has_trailing_dot and output:
            output.append("")
        return "/".join(output)

    # ----- predicates ------------------------------------------------------

    def is_hierarchical(self) -> bool:
        return self._authority is not None or (
            self._path is not None and self._path.startswith("/")
        )

    def is_file(self) -> bool:
        return self._scheme == "file"

    def is_platform_resource(self) -> bool:
        return (
            self._scheme == "platform"
            and self._path is not None
            and self._path.startswith("/resource")
        )

    def is_platform_plugin(self) -> bool:
        return (
            self._scheme == "platform"
            and self._path is not None
            and self._path.startswith("/plugin")
        )

    def is_archive(self) -> bool:
        return self._scheme in ("archive", "jar", "zip")

    def is_relative(self) -> bool:
        return self._scheme is None

    # ----- string / identity ----------------------------------------------

    def __str__(self) -> str:
        result = ""
        if self._scheme:
            result += self._scheme + ":"
        if self._authority:
            result += "//" + self._authority
        if self._path:
            result += self._path
        if self._query:
            result += "?" + self._query
        if self._fragment:
            result += "#" + self._fragment
        return result

    def __repr__(self) -> str:
        return f"URI({str(self)!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, URI) and str(self) == str(other)

    def __hash__(self) -> int:
        return hash(str(self))
