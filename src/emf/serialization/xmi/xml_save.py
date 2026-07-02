"""XMLSave — serialize EObjects to XML/XMI.

Mirrors ``src/xmi/XMLSave.ts``. Builds the document as a list of string
fragments (no DOM), matching the reference's output shape: XML declaration,
namespace declarations on the root (``xmlns:xmi``/``xmi:version``/``xmlns:xsi``/
package prefixes), attributes for data values and single same-document refs,
nested elements for containment, ``href`` elements for cross-document refs,
``xsi:type`` for polymorphic values, and an ``xmi:XMI`` wrapper for >1 roots.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from emf.collections.elist import EList
from emf.ecore.feature import EAttribute, EReference
from emf.resource.uri import URI
from emf.serialization.xmi.constants import XMI_URI, XSI_URI
from emf.serialization.xmi.xml_helper import XMLHelper

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.ecore.package import EPackage
    from emf.resource.resource import Resource


class XMLSave:
    """Serializes a resource's contents to an XML string."""

    def __init__(self, helper: XMLHelper | None = None) -> None:
        self._helper = helper or XMLHelper()
        self._resource: Resource | None = None
        self._output: list[str] = []
        self._indent = 0
        self._indent_str = "  "

    def save(self, resource: Resource, options: dict[str, Any] | None = None) -> str:
        self._resource = resource
        self._output = []
        self._indent = 0
        if options:
            self._helper.set_options(options)

        self._output.append('<?xml version="1.0" encoding="UTF-8"?>\n')
        contents = resource.get_contents()
        if len(contents) > 1:
            self._save_multiple_roots(list(contents))
        else:
            for root in contents:
                self._save_object(root, True)
        return "".join(self._output)

    def _save_multiple_roots(self, contents: list[EObject]) -> None:
        all_packages: list[EPackage] = []
        for root in contents:
            for pkg in self._collect_packages(root):
                if pkg not in all_packages:
                    all_packages.append(pkg)

        self._output.append("<xmi:XMI")
        self._output.append(f' xmlns:xmi="{XMI_URI}"')
        self._output.append(' xmi:version="2.0"')
        self._output.append(f' xmlns:xsi="{XSI_URI}"')
        written: set[str] = set()
        for pkg in all_packages:
            ns_uri = pkg.ns_uri
            prefix = self._get_prefix(pkg)
            if ns_uri and prefix and prefix not in written:
                self._output.append(f' xmlns:{prefix}="{ns_uri}"')
                written.add(prefix)
        self._output.append(">\n")
        self._indent += 1
        for root in contents:
            self._save_object(root, False)
        self._indent -= 1
        self._output.append("</xmi:XMI>\n")

    def _save_object(self, obj: EObject, is_root: bool) -> None:
        eclass = obj.e_class()
        assert eclass is not None
        package = eclass.e_package
        prefix = self._get_prefix(package) if package is not None else ""
        local_name = eclass.name or "Object"
        qname = f"{prefix}:{local_name}" if prefix else local_name

        self._write_indent()
        self._output.append(f"<{qname}")
        if is_root:
            self._write_namespaces(obj)
        self._write_attributes(obj)

        if self._has_element_content(obj):
            self._output.append(">\n")
            self._indent += 1
            self._write_elements(obj)
            self._indent -= 1
            self._write_indent()
            self._output.append(f"</{qname}>\n")
        else:
            self._output.append("/>\n")

    def _write_namespaces(self, obj: EObject) -> None:
        packages = self._collect_packages(obj)
        self._output.append(f' xmlns:xmi="{XMI_URI}"')
        self._output.append(' xmi:version="2.0"')
        self._output.append(f' xmlns:xsi="{XSI_URI}"')
        written: set[str] = set()
        for pkg in packages:
            ns_uri = pkg.ns_uri
            prefix = self._get_prefix(pkg)
            if ns_uri and prefix and prefix not in written:
                self._output.append(f' xmlns:{prefix}="{ns_uri}"')
                written.add(prefix)

    def _collect_packages(self, obj: EObject) -> list[EPackage]:
        packages: list[EPackage] = []

        def collect(o: EObject) -> None:
            eclass = o.e_class()
            if eclass is not None:
                pkg = eclass.e_package
                if pkg is not None and pkg not in packages:
                    packages.append(pkg)
            for content in o.e_contents():
                collect(content)

        collect(obj)
        return packages

    def _get_prefix(self, pkg: EPackage) -> str:
        return pkg.ns_prefix or pkg.name or "ns"

    def _write_attributes(self, obj: EObject) -> None:
        eclass = obj.e_class()
        assert eclass is not None
        for feature in eclass.e_all_structural_features():
            if feature.transient or feature.derived:
                continue
            if isinstance(feature, EAttribute):
                value = obj.e_get(feature)
                if value is None:
                    continue
                if value != feature.default_value:
                    string_value = self._convert_to_string(feature, value)
                    name = self._helper.get_serialized_feature_name(feature)
                    self._output.append(f' {name}="{self._escape(string_value)}"')
            elif isinstance(feature, EReference) and not feature.containment:
                value = obj.e_get(feature)
                if value is None:
                    continue
                name = self._helper.get_serialized_feature_name(feature)
                if not feature.many:
                    resolved = self._resolve_value(value, obj)
                    if resolved is None:
                        continue
                    if isinstance(resolved, str):
                        self._output.append(f' {name}="{self._escape(resolved)}"')
                    else:
                        href = self._get_type_prefixed_href(feature, resolved)
                        if href:
                            self._output.append(f' {name}="{self._escape(href)}"')
                elif isinstance(value, EList | list):
                    same_doc: list[str] = []
                    for ref_obj in value:
                        resolved = self._resolve_value(ref_obj, obj)
                        if resolved is None or isinstance(resolved, str):
                            continue
                        if resolved.e_resource() is self._resource:
                            href = self._get_href(resolved)
                            if href:
                                same_doc.append(href)
                    if same_doc:
                        self._output.append(f' {name}="{self._escape(" ".join(same_doc))}"')

    def _get_href(self, obj: EObject) -> str | None:
        if obj.e_is_proxy():
            proxy_uri = obj.e_proxy_uri()
            return str(proxy_uri) if proxy_uri is not None else None

        intra = self._get_intra_resource_fragment(obj)
        if intra:
            return intra

        resource = obj.e_resource()
        if resource is not None:
            fragment = resource.get_uri_fragment(obj)
            if fragment:
                if resource is self._resource:
                    return fragment if fragment.startswith("/") else f"/{fragment}"
                uri = resource.get_uri()
                return f"{uri}#{fragment}" if uri is not None else f"#{fragment}"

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

    def _get_intra_resource_fragment(self, obj: EObject) -> str | None:
        if self._resource is None:
            return None
        path: list[str] = []
        pkg: EPackage | None = None
        containing_class = getattr(obj, "e_containing_class", None)
        if containing_class is not None:
            feature_name = getattr(obj, "name", None)
            class_name = containing_class.name
            if not feature_name or not class_name:
                return None
            path.extend([class_name, feature_name])
            pkg = containing_class.e_package
        elif getattr(obj, "e_package", None) is not None:
            name = getattr(obj, "name", None)
            if not name:
                return None
            path.append(name)
            pkg = obj.e_package  # type: ignore[attr-defined]
        if pkg is None:
            return None
        while pkg is not None:
            super_pkg = pkg.e_super_package
            if super_pkg is None:
                break
            if pkg.name:
                path.insert(0, pkg.name)
            pkg = super_pkg
        for root in self._resource.get_contents():
            if root is pkg:
                return "#//" + "/".join(path)
        return None

    def _get_type_prefixed_href(self, ref: EReference, value: EObject) -> str | None:
        href = self._get_href(value)
        if not href or href.startswith("/") or href.startswith("#"):
            return href
        declared = ref.e_type
        actual = value.e_class()
        if (
            declared is not None
            and actual is not None
            and actual is not declared
            and getattr(declared, "abstract", False)
        ):
            actual_pkg = actual.e_package
            if actual_pkg is not None:
                prefix = self._get_prefix(actual_pkg)
                if prefix and actual.name:
                    return f"{prefix}:{actual.name} {href}"
        return href

    def _has_element_content(self, obj: EObject) -> bool:
        eclass = obj.e_class()
        assert eclass is not None
        for feature in eclass.e_all_structural_features():
            if not isinstance(feature, EReference) or feature.transient:
                continue
            value = obj.e_get(feature)
            if value is None:
                continue
            if feature.containment:
                if isinstance(value, EList | list):
                    if len(value) > 0:
                        return True
                else:
                    return True
            elif feature.many and isinstance(value, EList | list) and len(value) > 0:
                for ref_obj in value:
                    if ref_obj.e_resource() is not self._resource:
                        return True
        return False

    def _write_elements(self, obj: EObject) -> None:
        eclass = obj.e_class()
        assert eclass is not None
        for feature in eclass.e_all_structural_features():
            if not isinstance(feature, EReference) or feature.transient:
                continue
            value = obj.e_get(feature)
            if value is None:
                continue
            if feature.containment:
                if isinstance(value, EList | list):
                    for child in value:
                        self._write_element(feature, child)
                else:
                    self._write_element(feature, value)
            elif feature.many and isinstance(value, EList | list) and len(value) > 0:
                name = self._helper.get_serialized_feature_name(feature)
                for ref_obj in value:
                    resolved = self._resolve_value(ref_obj, obj)
                    if resolved is None:
                        continue
                    if not isinstance(resolved, str) and resolved.e_resource() is self._resource:
                        continue
                    href = resolved if isinstance(resolved, str) else self._get_href(resolved)
                    if href:
                        self._write_indent()
                        self._output.append(f'<{name} href="{self._escape(href)}"/>\n')

    def _write_element(self, feature: EReference, value: EObject) -> None:
        name = self._helper.get_serialized_feature_name(feature) or "element"
        self._write_indent()
        self._output.append(f"<{name}")

        declared = feature.e_type
        actual = value.e_class()
        if declared is not None and actual is not None and actual is not declared:
            pkg = actual.e_package
            prefix = self._get_prefix(pkg) if pkg is not None else ""
            type_name = f"{prefix}:{actual.name}" if prefix else actual.name
            self._output.append(f' xsi:type="{type_name}"')

        self._write_attributes(value)
        if self._has_element_content(value):
            self._output.append(">\n")
            self._indent += 1
            self._write_elements(value)
            self._indent -= 1
            self._write_indent()
            self._output.append(f"</{name}>\n")
        else:
            self._output.append("/>\n")

    def _resolve_value(self, value: Any, owner: EObject) -> Any:
        if value is None:
            return value
        if hasattr(value, "e_is_proxy") and value.e_is_proxy():
            resolved = owner.e_resolve_proxy(value)
            if resolved is not value and not (
                hasattr(resolved, "e_is_proxy") and resolved.e_is_proxy()
            ):
                return resolved
            proxy_uri = value.e_proxy_uri()
            if proxy_uri is not None and self._resource is not None:
                rs = self._resource.get_resource_set()
                if rs is not None:
                    uri_str = str(proxy_uri)
                    hash_index = uri_str.find("#")
                    if hash_index >= 0:
                        fragment = uri_str[hash_index + 1 :]
                        target = self._resource
                        if hash_index > 0:
                            target = (
                                rs.get_resource(URI.create_uri(uri_str[:hash_index]), True)
                                or self._resource
                            )
                        found = target.get_e_object(fragment)
                        if found is not None:
                            return found
            return str(proxy_uri) if proxy_uri is not None else None
        return value

    def _convert_to_string(self, attr: EAttribute, value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int | float):
            return str(value)
        if isinstance(value, EList | list):
            return " ".join(self._convert_single(attr, v) for v in value if v is not None)
        return self._convert_single(attr, value)

    def _convert_single(self, attr: EAttribute, value: Any) -> str:
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, str | int | float):
            return str(value)
        e_type = attr.e_type
        if e_type is not None and e_type.e_package is not None:
            factory = e_type.e_package.e_factory_instance
            return factory.convert_to_string(e_type, value)  # type: ignore[arg-type]
        return str(value)

    def _escape(self, text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&apos;")
        )

    def _write_indent(self) -> None:
        self._output.append(self._indent_str * self._indent)


class XMISave(XMLSave):
    """XMI-flavored save (identical output shape for the supported cases)."""
