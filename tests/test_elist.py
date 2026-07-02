"""EList core semantics (port of the EMF-semantic parts of ``tests/EList.test.ts``).

The TS suite also covers Array-compatibility helpers (push/pop/splice/filter/map);
in Python those are native list/sequence operations and are exercised via the
``MutableSequence`` protocol checks below.
"""

from __future__ import annotations

import pytest

from emf import EList


@pytest.fixture
def lst() -> EList[str]:
    e: EList[str] = EList()
    e.add("a")
    e.add("b")
    e.add("c")
    return e


class TestEmfApi:
    def test_size_and_is_empty(self) -> None:
        e: EList[int] = EList()
        assert e.size() == 0
        assert e.is_empty() is True
        e.add(1)
        assert e.size() == 1
        assert e.is_empty() is False

    def test_get_contains_index_of(self, lst: EList[str]) -> None:
        assert lst.get(0) == "a"
        assert lst.contains("b") is True
        assert lst.contains("z") is False
        assert lst.index_of("c") == 2
        assert lst.index_of("z") == -1

    def test_set_returns_old(self, lst: EList[str]) -> None:
        old = lst.set(1, "B")
        assert old == "b"
        assert lst.get(1) == "B"

    def test_add_at(self, lst: EList[str]) -> None:
        lst.add_at(1, "x")
        assert lst.to_array() == ["a", "x", "b", "c"]

    def test_add_all_and_add_all_at(self) -> None:
        e: EList[str] = EList()
        assert e.add_all(["a", "b"]) is True
        assert e.add_all([]) is False
        e.add_all_at(1, ["x", "y"])
        assert e.to_array() == ["a", "x", "y", "b"]

    def test_remove_returns_bool(self, lst: EList[str]) -> None:
        assert lst.remove("b") is True
        assert lst.remove("z") is False
        assert lst.to_array() == ["a", "c"]

    def test_remove_at_returns_element(self, lst: EList[str]) -> None:
        assert lst.remove_at(0) == "a"
        assert lst.to_array() == ["b", "c"]

    def test_clear(self, lst: EList[str]) -> None:
        lst.clear()
        assert lst.size() == 0

    def test_move(self, lst: EList[str]) -> None:
        moved = lst.move(2, 0)  # move "a" to index 2
        assert moved == "a"
        assert lst.to_array() == ["b", "c", "a"]

    def test_get_out_of_range(self, lst: EList[str]) -> None:
        with pytest.raises(IndexError):
            lst.get(99)


class TestMutableSequenceProtocol:
    def test_len_index_iter_contains(self, lst: EList[str]) -> None:
        assert len(lst) == 3
        assert lst[0] == "a"
        assert list(lst) == ["a", "b", "c"]
        assert "b" in lst

    def test_append_and_setitem_and_delitem(self) -> None:
        e: EList[str] = EList()
        e.append("a")
        e.append("b")
        assert list(e) == ["a", "b"]
        e[0] = "A"
        assert e[0] == "A"
        del e[0]
        assert list(e) == ["b"]

    def test_negative_index(self, lst: EList[str]) -> None:
        assert lst[-1] == "c"
