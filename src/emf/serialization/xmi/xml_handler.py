"""XMLHandler — SAX-style content handler that builds EObjects from XML/XMI.

Mirrors ``src/xmi/XMLHandler.ts``. Maintains element/object/type stacks, creates
top-level objects and nested feature values, defers cross references, and
resolves them (or creates proxies) at end of document.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from emf.ecore.classifier import EClass, EClassifier, EDataType
from emf.ecore.factory import EFactory
from emf.ecore.feature import EReference
from emf.registry.package_registry import PackageRegistry
from emf.resource.eproxy import EProxyImpl
from emf.resource.uri import URI
from emf.serialization.xmi.constants import (
    HREF_ATTRIB,
    ID_ATTRIB,
    NIL_ATTRIB,
    SCHEMA_LOCATION_ATTRIB,
    TYPE_ATTRIB,
    XMI_URI,
    XML_NS,
    XSI_URI,
)
from emf.serialization.xmi.xml_helper import (
    DATATYPE_IS_MANY,
    DATATYPE_SINGLE,
    XMLHelper,
)

if TYPE_CHECKING:
    from emf.ecore.eobject import EObject
    from emf.ecore.factory import EFactory
    from emf.ecore.feature import EStructuralFeature
    from emf.ecore.package import EPackage
    from emf.resource.resource import Resource

OBJECT_TYPE = "object"
ERROR_TYPE = "error"
REFERENCE_TYPE = "reference"
XMI_WRAPPER_TYPE = "xmiWrapper"

#: Fallback factory for converting data-type literals whose type has no package.
_DEFAULT_FACTORY = EFactory()


def resolve_classifier_in_package(pkg: EPackage, fragment: str) -> EClassifier | None:
    """Resolve a classifier fragment path, navigating subpackages."""
    path = fragment.lstrip("/")
    if not path:
        return None
    segments = path.split("/")
    if len(segments) == 1:
        return pkg.get_e_classifier(segments[0])
    current: EPackage | None = pkg
    for name in segments[:-1]:
        nxt: EPackage | None = None
        if current is not None:
            for sub in current.e_subpackages:
                if sub.name == name:
                    nxt = sub
                    break
        current = nxt
        if current is None:
            return None
    assert current is not None
    return current.get_e_classifier(segments[-1])


class AttributesImpl:
    """Minimal SAX attributes container used by the handler."""

    def __init__(self) -> None:
        self._attrs: list[tuple[str, str, str, str]] = []

    def add(self, qname: str, local_name: str, uri: str, value: str) -> None:
        self._attrs.append((qname, local_name, uri, value))

    def clear(self) -> None:
        self._attrs = []

    def get_length(self) -> int:
        return len(self._attrs)

    def get_qname(self, index: int) -> str:
        return self._attrs[index][0]

    def get_local_name(self, index: int) -> str:
        return self._attrs[index][1]

    def get_uri(self, index: int) -> str:
        return self._attrs[index][2]

    def get_value(self, index: int) -> str:
        return self._attrs[index][3]

    def get_value_by_qname(self, qname: str) -> str | None:
        for q, _, _, value in self._attrs:
            if q == qname:
                return value
        return None

    def get_value_by_name(self, uri: str, local_name: str) -> str | None:
        for _, local, u, value in self._attrs:
            if u == uri and local == local_name:
                return value
        return None


class _SingleReference:
    __slots__ = ("obj", "feature", "value", "position")

    def __init__(
        self, obj: EObject, feature: EStructuralFeature, value: str, position: int
    ) -> None:
        self.obj = obj
        self.feature = feature
        self.value = value
        self.position = position


class XMLHandler:
    """Builds the model tree from SAX events."""

    def __init__(self, resource: Resource, helper: XMLHelper, options: dict[str, Any]) -> None:
        self.resource = resource
        self.helper = helper
        rs = resource.get_resource_set()
        self.package_registry: PackageRegistry = (
            rs.get_package_registry() if rs is not None else PackageRegistry.INSTANCE
        )
        self.extent = resource.get_contents()

        self.elements: list[str] = []
        self.objects: list[EObject | None] = []
        self.types: list[str | EStructuralFeature] = []
        self.prefixes_to_factories: dict[str, EFactory] = {}
        self.uris_to_locations: dict[str, URI] = {}
        self.forward_single_references: list[_SingleReference] = []
        self.attribs: AttributesImpl | None = None
        self.text: str | None = None
        self.is_root = True
        self.needs_push_context = False
        self.errors: list[str] = []
        if options:
            self.helper.set_options(options)

    # ----- SAX events ------------------------------------------------------

    def start_element(
        self, uri: str, local_name: str, qname: str, attributes: AttributesImpl
    ) -> None:
        self.attribs = attributes
        if self.needs_push_context:
            self.helper.push_context()
        self.needs_push_context = True
        self.elements.append(qname)
        if self.is_root:
            self._handle_schema_location()
        prefix = self.helper.get_prefix(uri if uri else None) or ""
        self._process_element(qname, prefix, local_name)

    def start_prefix_mapping(self, prefix: str, uri: str) -> None:
        if self.needs_push_context:
            self.helper.push_context()
            self.needs_push_context = False
        self.helper.add_prefix(prefix, uri)
        self.prefixes_to_factories.pop(prefix, None)

    def characters(self, text: str) -> None:
        if self.text is None:
            self.text = text
        else:
            self.text += text

    def end_element(self, uri: str, local_name: str, qname: str) -> None:
        if self.elements:
            self.elements.pop()
        type_ = self.types.pop() if self.types else None
        if type_ == OBJECT_TYPE:
            self.objects.pop()
            self.text = None
        elif type_ in (ERROR_TYPE, REFERENCE_TYPE, XMI_WRAPPER_TYPE):
            self.objects.pop()
            self.text = None
        elif type_ is not None:
            eobject = self.objects.pop() if self.objects else None
            if eobject is None and self.objects:
                eobject = self.objects[-1]
            if eobject is not None:
                self._set_feature_value(eobject, type_, self.text)  # type: ignore[arg-type]
            self.text = None
        self.helper.pop_context_with_factories(self.prefixes_to_factories)

    def end_document(self) -> None:
        self.helper.pop_context()
        self._handle_forward_references()

    # ----- element processing ---------------------------------------------

    def _process_element(self, name: str, prefix: str, local_name: str) -> None:
        if self.is_root:
            self.is_root = False
            self._record_header_information()
        if prefix == "xmi" and local_name == "XMI":
            self.objects.append(None)
            self.types.append(XMI_WRAPPER_TYPE)
            return
        is_top = len(self.objects) == 0 or (
            len(self.objects) == 1 and self.types[0] == XMI_WRAPPER_TYPE
        )
        if is_top:
            self._create_top_object(prefix, local_name)
        else:
            self._handle_feature(prefix, local_name)

    def _create_top_object(self, prefix: str, local_name: str) -> None:
        factory = self._get_factory_for_prefix(prefix)
        if factory is None:
            self._error(f"Package not found for prefix '{prefix}'")
            self._process_object(None)
            return
        e_type = self._get_xsi_type()
        eobject: EObject | None = None
        if e_type:
            eobject = self._create_object_by_type(prefix, e_type)
        else:
            type_ = self.helper.get_type(factory, local_name)
            if type_ is not None:
                eobject = self.helper.create_object(factory, type_)
        if eobject is not None:
            self._process_top_object(eobject)
            self._handle_object_attribs(eobject)
        else:
            self._error(f"Cannot create object for '{local_name}'")
            self._process_object(None)

    def _get_xsi_type(self) -> str | None:
        if self.attribs is None:
            return None
        by_uri = self.attribs.get_value_by_name(XSI_URI, TYPE_ATTRIB)
        return by_uri or self.attribs.get_value_by_qname("xmi:type")

    def _create_object_by_type(self, prefix: str, type_name: str) -> EObject | None:
        type_prefix = prefix
        local_type = type_name
        if ":" in type_name:
            type_prefix, local_type = type_name.split(":", 1)
        factory = self._get_factory_for_prefix(type_prefix)
        if factory is None:
            self._error(f"Factory not found for type '{type_name}'")
            return None
        type_ = self.helper.get_type(factory, local_type)
        if type_ is None:
            self._error(f"Type '{local_type}' not found")
            return None
        return self.helper.create_object(factory, type_)

    def _process_top_object(self, obj: EObject) -> None:
        self.extent.add(obj)
        self._process_object(obj)

    def _process_object(self, obj: EObject | None) -> None:
        self.objects.append(obj)
        self.types.append(OBJECT_TYPE if obj is not None else ERROR_TYPE)

    def _handle_object_attribs(self, obj: EObject) -> None:
        if self.attribs is None:
            return
        for i in range(self.attribs.get_length()):
            qname = self.attribs.get_qname(i)
            value = self.attribs.get_value(i)
            uri = self.attribs.get_uri(i)
            local_name = self.attribs.get_local_name(i)
            if qname.startswith(XML_NS):
                continue
            if uri == XSI_URI:
                continue
            if uri == XMI_URI:
                if local_name == ID_ATTRIB:
                    self._handle_id(obj, value)
                continue
            self._set_attrib_value(obj, local_name or qname, value)

    def _handle_id(self, obj: EObject, id_value: str) -> None:
        setter = getattr(self.resource, "set_id", None)
        if callable(setter):
            setter(obj, id_value)

    def _set_attrib_value(self, obj: EObject, name: str, value: str) -> None:
        feature = self.helper.get_feature(obj.e_class(), None, name)  # type: ignore[arg-type]
        if feature is not None:
            self._set_feature_value(obj, feature, value, -2)

    def _handle_feature(self, prefix: str, local_name: str) -> None:
        peek = self.objects[-1] if self.objects else None
        if peek is None:
            self.objects.append(None)
            self.types.append(ERROR_TYPE)
            self._error(f"Feature '{local_name}' has no parent object")
            return
        feature = self.helper.get_feature_with_element(peek.e_class(), None, local_name, True)  # type: ignore[arg-type]
        if feature is None:
            self.objects.append(None)
            self.types.append(ERROR_TYPE)
            self._error(f"Unknown feature '{local_name}' for type '{peek.e_class().name}'")  # type: ignore[union-attr]
            return
        kind = self.helper.get_feature_kind(feature)
        if kind in (DATATYPE_SINGLE, DATATYPE_IS_MANY):
            self.objects.append(None)
            self.types.append(feature)
            if not self._is_null():
                self.text = ""
        else:
            self._create_object(peek, feature)

    def _is_null(self) -> bool:
        if self.attribs is None:
            return False
        return self.attribs.get_value_by_name(XSI_URI, NIL_ATTRIB) == "true"

    def _create_object(self, parent: EObject, feature: EStructuralFeature) -> None:
        href = None
        if self.attribs is not None:
            href = self.attribs.get_value_by_qname(HREF_ATTRIB) or self.attribs.get_value_by_name(
                "", HREF_ATTRIB
            )
        if href:
            assert isinstance(feature, EReference)
            self._set_value_from_id(parent, feature, href, -1)
            self.objects.append(None)
            self.types.append(REFERENCE_TYPE)
            return

        xsi_type = self._get_xsi_type()
        eobject: EObject | None = None
        if xsi_type:
            eobject = self._create_object_by_type("", xsi_type)
        else:
            e_type = feature.e_type
            if isinstance(e_type, EClass) and not e_type.abstract:
                pkg = e_type.e_package
                if pkg is not None:
                    eobject = pkg.e_factory_instance.create(e_type)
        if eobject is not None:
            self.helper.set_value(parent, feature, eobject, -1)
            self._handle_object_attribs(eobject)
        self._process_object(eobject)

    def _set_feature_value(
        self, eobject: EObject, feature: EStructuralFeature, value: str | None, position: int = -1
    ) -> None:
        if value is None:
            return
        if not isinstance(feature, EReference):
            e_type = feature.e_type
            converted: Any = value
            if isinstance(e_type, EDataType):
                factory = (
                    e_type.e_package.e_factory_instance
                    if e_type.e_package is not None
                    else _DEFAULT_FACTORY
                )
                converted = factory.create_from_string(e_type, value)
            self.helper.set_value(eobject, feature, converted, position)
        elif feature.many:
            for token in value.split():
                if token:
                    self._set_value_from_id(eobject, feature, token, -1)
        else:
            self._set_value_from_id(eobject, feature, value, position)

    def _set_value_from_id(
        self, eobject: EObject, feature: EReference, id_value: str, position: int = -1
    ) -> None:
        self.forward_single_references.append(
            _SingleReference(eobject, feature, id_value, position)
        )

    def _handle_forward_references(self) -> None:
        for ref in self.forward_single_references:
            resolved = self._resolve_reference(ref.value)
            if resolved is not None:
                self.helper.set_value(ref.obj, ref.feature, resolved, ref.position)
            else:
                proxy = self._create_proxy(ref.feature, ref.value)  # type: ignore[arg-type]
                if proxy is not None:
                    self.helper.set_value(ref.obj, ref.feature, proxy, ref.position)
                else:
                    self._error(f"Unresolved reference '{ref.value}'")
        self.forward_single_references = []

    def _create_proxy(self, feature: EReference, uri_value: str) -> EObject | None:
        space = uri_value.find(" ")
        if space > 0:
            uri_value = uri_value[space + 1 :]
        hash_index = uri_value.find("#")
        resource_uri = self.resource.get_uri()
        base = str(resource_uri) if resource_uri is not None else ""
        if hash_index > 0:
            proxy_uri = URI.create_uri(uri_value)
        elif hash_index == 0:
            proxy_uri = URI.create_uri(base + uri_value if base else uri_value)
        else:
            proxy_uri = URI.create_uri(f"{base}#{uri_value}" if base else f"#{uri_value}")
        e_type = feature.e_type
        eclass = e_type if isinstance(e_type, EClass) else None
        proxy = EProxyImpl(proxy_uri, eclass)
        proxy.e_set_resource(self.resource)
        return proxy  # type: ignore[return-value]

    def _resolve_reference(self, ref: str) -> EObject | None:
        space = ref.find(" ")
        if space > 0:
            ref = ref[space + 1 :]
        hash_index = ref.find("#")
        if hash_index > 0:
            base_uri = ref[:hash_index]
            fragment = ref[hash_index + 1 :]
            current = self.resource.get_uri()
            if current is not None and str(current) == base_uri:
                return self.resource.get_e_object(fragment)
            pkg = self.package_registry.get_e_package(base_uri)
            if pkg is not None:
                return self._resolve_fragment_in_package(pkg, fragment)
            for root in self.resource.get_contents():
                if getattr(root, "ns_uri", None) == base_uri:
                    return self._resolve_fragment_in_package(root, fragment)  # type: ignore[arg-type]
            rs = self.resource.get_resource_set()
            if rs is not None:
                external = rs.get_resource(URI.create_uri(base_uri), True)
                if external is not None:
                    return external.get_e_object(fragment)
            return None
        if ref.startswith("#"):
            return self.resource.get_e_object(ref[1:])
        return self.resource.get_e_object(ref)

    def _resolve_fragment_in_package(self, pkg: EPackage, fragment: str) -> EObject | None:
        path = fragment.lstrip("/")
        if not path:
            return pkg
        classifier = resolve_classifier_in_package(pkg, path)
        if classifier is not None:
            return classifier
        segments = path.split("/")
        if len(segments) >= 2:
            current = pkg
            for name in segments[:-2]:
                found = None
                for sub in current.e_subpackages:
                    if sub.name == name:
                        found = sub
                        break
                if found is None:
                    return None
                current = found
            classifier = current.get_e_classifier(segments[-2])
            if isinstance(classifier, EClass):
                feature = classifier.get_e_structural_feature(segments[-1])
                if feature is not None:
                    return feature
        return None

    def _get_factory_for_prefix(self, prefix: str) -> EFactory | None:
        factory = self.prefixes_to_factories.get(prefix)
        if factory is not None:
            return factory
        ns_uri = self.helper.get_uri(prefix)
        if ns_uri:
            pkg = self.package_registry.get_e_package(ns_uri)
            if pkg is not None:
                factory = pkg.e_factory_instance
                self.prefixes_to_factories[prefix] = factory
                return factory
        return None

    def _handle_schema_location(self) -> None:
        if self.attribs is None:
            return
        loc = self.attribs.get_value_by_name(XSI_URI, SCHEMA_LOCATION_ATTRIB)
        if loc:
            tokens = loc.split()
            for i in range(0, len(tokens) - 1, 2):
                self.uris_to_locations[tokens[i]] = URI.create_uri(tokens[i + 1])

    def _record_header_information(self) -> None:
        pass

    def _error(self, message: str) -> None:
        self.errors.append(message)

    def get_errors(self) -> list[str]:
        return self.errors


class XMIHandler(XMLHandler):
    """XMI-specific handler (xmi:type, xmi:id)."""
