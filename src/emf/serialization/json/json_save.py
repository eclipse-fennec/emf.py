"""JSONSave — serialize EObjects to emfjson-compatible JSON.

Mirrors ``src/json/JSONSave.ts``. Output shape:

- ``eClass``: type URI ``nsURI#//ClassName`` (root + polymorphic types)
- attributes: JSON primitives (or ``factory.convert_to_string`` for complex types)
- containment references: nested objects / arrays
- cross references: ``{"$ref": "uri#fragment"}``
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from emf.collections.elist import EList
from emf.ecore.feature import EAttribute, EReference

if TYPE_CHECKING:
    from emf.ecore.classifier import EClass
    from emf.ecore.eobject import EObject
    from emf.ecore.feature import EStructuralFeature
    from emf.resource.resource import Resource

OPTION_SERIALIZE_TYPE = "SERIALIZE_TYPE"
OPTION_INDENT = "INDENT"

SERIALIZE_TYPE_ALWAYS = "always"
SERIALIZE_TYPE_POLYMORPHIC = "polymorphic"


class JSONSave:
    """Serializes a resource's contents to a JSON string."""

    def __init__(self) -> None:
        self._resource: Resource | None = None
        self._serialize_type = SERIALIZE_TYPE_POLYMORPHIC
        self._indent: int | None = 2

    def save(self, resource: Resource, options: dict[str, Any] | None = None) -> str:
        self._resource = resource
        if options:
            if OPTION_SERIALIZE_TYPE in options:
                self._serialize_type = options[OPTION_SERIALIZE_TYPE]
            if OPTION_INDENT in options:
                self._indent = options[OPTION_INDENT]

        contents = resource.get_contents()
        if contents.size() == 0:
            return "{}"
        if contents.size() == 1:
            return self._dumps(self.save_object(contents.get(0), None, True))
        return self._dumps([self.save_object(root, None, True) for root in contents])

    def _dumps(self, value: Any) -> str:
        return json.dumps(value, indent=self._indent, ensure_ascii=False)

    def save_object(
        self, obj: EObject, feature: EStructuralFeature | None = None, is_root: bool = False
    ) -> dict[str, Any]:
        result: dict[str, Any] = {}
        eclass = obj.e_class()
        assert eclass is not None

        if self._should_save_type(obj, feature, is_root):
            result["eClass"] = self._get_eclass_uri(eclass)

        for feat in eclass.e_all_structural_features():
            if feat.transient or feat.derived:
                continue
            value = obj.e_get(feat)
            if value is None:
                continue
            if isinstance(feat, EReference):
                if feat.containment:
                    self._save_containment(result, feat, value)
                else:
                    self._save_cross_reference(result, feat, value)
            else:
                assert isinstance(feat, EAttribute)
                self._save_attribute(result, feat, value)

        return result

    # ----- attributes ------------------------------------------------------

    def _save_attribute(self, result: dict[str, Any], attr: EAttribute, value: Any) -> None:
        if not attr.many and value == attr.default_value:
            return
        name = attr.name
        assert name is not None
        if attr.many:
            items = list(value) if isinstance(value, EList | list) else [value]
            if not items:
                return
            result[name] = [self._convert_attribute_value(attr, v) for v in items]
        else:
            result[name] = self._convert_attribute_value(attr, value)

    def _convert_attribute_value(self, attr: EAttribute, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str | bool | int | float):
            return value
        e_type = attr.e_type
        if e_type is not None and e_type.e_package is not None:
            factory = e_type.e_package.e_factory_instance
            return factory.convert_to_string(e_type, value)  # type: ignore[arg-type]
        return str(value)

    # ----- references ------------------------------------------------------

    def _save_containment(self, result: dict[str, Any], ref: EReference, value: Any) -> None:
        name = ref.name
        assert name is not None
        if ref.many:
            items = list(value) if isinstance(value, EList | list) else [value]
            if not items:
                return
            result[name] = [self._save_contained_child(child, ref) for child in items]
        else:
            result[name] = self._save_contained_child(value, ref)

    def _save_contained_child(self, child: EObject, ref: EReference) -> dict[str, Any]:
        if child.e_is_proxy():
            href = child.e_proxy_uri()
            if href is not None:
                return {"$ref": str(href)}
        return self.save_object(child, ref)

    def _save_cross_reference(self, result: dict[str, Any], ref: EReference, value: Any) -> None:
        name = ref.name
        assert name is not None
        if ref.many:
            items = list(value) if isinstance(value, EList | list) else [value]
            refs = [{"$ref": h} for h in (self._get_href(i) for i in items) if h is not None]
            if refs:
                result[name] = refs
        else:
            href = self._get_href(value)
            if href is not None:
                result[name] = {"$ref": href}

    # ----- helpers ---------------------------------------------------------

    def _should_save_type(
        self, obj: EObject, feature: EStructuralFeature | None, is_root: bool
    ) -> bool:
        if self._serialize_type == SERIALIZE_TYPE_ALWAYS:
            return True
        if is_root:
            return True
        if isinstance(feature, EReference):
            declared_type = feature.e_type
            actual_type = obj.e_class()
            return (
                declared_type is not None
                and actual_type is not None
                and declared_type is not actual_type
            )
        return False

    def _get_eclass_uri(self, eclass: EClass) -> str:
        pkg = eclass.e_package
        ns_uri = pkg.ns_uri if pkg is not None else None
        name = eclass.name
        if ns_uri and name:
            return f"{ns_uri}#//{name}"
        return name or "Unknown"

    def _get_href(self, obj: EObject) -> str | None:
        if obj.e_is_proxy():
            proxy_uri = obj.e_proxy_uri()
            return str(proxy_uri) if proxy_uri is not None else None

        resource = obj.e_resource()
        if resource is not None:
            fragment = resource.get_uri_fragment(obj)
            uri = resource.get_uri()
            if uri is not None and fragment:
                return f"{uri}#{fragment}"
            if fragment:
                return f"#{fragment}"

        # Metamodel fallbacks (feature / classifier / named element).
        containing_class = getattr(obj, "e_containing_class", None)
        if containing_class is not None:
            pkg = containing_class.e_package
            if pkg is not None and pkg.ns_uri and containing_class.name and obj.name:  # type: ignore[attr-defined]
                return f"{pkg.ns_uri}#//{containing_class.name}/{obj.name}"  # type: ignore[attr-defined]
        e_package = getattr(obj, "e_package", None)
        name = getattr(obj, "name", None)
        if e_package is not None and e_package.ns_uri and name:
            return f"{e_package.ns_uri}#//{name}"
        if name:
            return f"//{name}"
        return None
