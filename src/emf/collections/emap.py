"""EMap — a map backed by a containment list of key/value entry objects.

Mirrors ``src/EMap.ts`` (Java EMF's ``BasicEMap``/``EcoreEMap``). An EMap *is* an
:class:`EObjectContainmentEList` of entry ``EObject`` s (each with ``key`` and
``value`` features); the map methods add key-based access on top. The
``BasicEMap`` + ``EMapContainmentEList`` split of the TS reference is merged into
one class (idiomatic adaptation). The key index is rebuilt on each map access,
since an entry's key may be assigned after it is added (e.g. during XMI load).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Generic, TypeVar, cast

from emf.collections.elist import EObjectContainmentEList

if TYPE_CHECKING:
    from emf.ecore.classifier import EClass
    from emf.ecore.eobject import EObject
    from emf.ecore.feature import EReference

K = TypeVar("K")
V = TypeVar("V")


class EMap(EObjectContainmentEList, Generic[K, V]):
    """A containment list of entry objects exposing map-style operations."""

    def __init__(self, owner: EObject, feature: EReference, entry_eclass: EClass) -> None:
        super().__init__(owner, feature)
        self._entry_eclass = entry_eclass
        key_feature = entry_eclass.get_e_structural_feature("key")
        value_feature = entry_eclass.get_e_structural_feature("value")
        if key_feature is None or value_feature is None:
            raise ValueError(
                f"Entry EClass '{entry_eclass.name}' must have 'key' and 'value' features"
            )
        self._key_feature = key_feature
        self._value_feature = value_feature

    def _build_index(self) -> dict[K, EObject]:
        index: dict[K, EObject] = {}
        for i in range(self.size()):
            entry = self.get(i)
            key = entry.e_get(self._key_feature)
            if key is not None:
                index[key] = entry
        return index

    def _new_entry(self) -> EObject:
        package = self._entry_eclass.e_package
        if package is not None:
            return package.e_factory_instance.create(self._entry_eclass)
        from emf.ecore.eobject import DynamicEObject

        return DynamicEObject(self._entry_eclass)

    # ----- map operations --------------------------------------------------

    def get_by_key(self, key: K) -> V | None:
        entry = self._build_index().get(key)
        if entry is None:
            return None
        return cast("V", entry.e_get(self._value_feature))

    def put_by_key(self, key: K, value: V) -> V | None:
        entry = self._build_index().get(key)
        if entry is not None:
            old_value = cast("V", entry.e_get(self._value_feature))
            entry.e_set(self._value_feature, value)
            return old_value
        entry = self._new_entry()
        entry.e_set(self._key_feature, key)
        entry.e_set(self._value_feature, value)
        self.add(entry)
        return None

    def remove_by_key(self, key: K) -> V | None:
        entry = self._build_index().get(key)
        if entry is None:
            return None
        old_value = cast("V", entry.e_get(self._value_feature))
        self.remove(entry)
        return old_value

    def contains_key(self, key: K) -> bool:
        return key in self._build_index()

    def contains_value(self, value: V) -> bool:
        return any(
            entry.e_get(self._value_feature) == value
            for entry in self._build_index().values()
        )

    def keys(self) -> list[K]:
        return list(self._build_index().keys())

    def map_values(self) -> list[V]:
        return [
            entry.e_get(self._value_feature) for entry in self._build_index().values()
        ]

    def to_map(self) -> dict[K, V]:
        return {
            key: entry.e_get(self._value_feature)
            for key, entry in self._build_index().items()
        }
