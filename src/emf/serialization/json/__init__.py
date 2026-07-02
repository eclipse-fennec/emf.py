"""emfjson-compatible JSON serialization."""

from emf.resource.resource import INSTANCE_FACTORY_REGISTRY
from emf.serialization.json.json_load import JSONLoad
from emf.serialization.json.json_resource import JSONResource, JSONResourceFactory
from emf.serialization.json.json_save import (
    OPTION_INDENT,
    OPTION_SERIALIZE_TYPE,
    SERIALIZE_TYPE_ALWAYS,
    SERIALIZE_TYPE_POLYMORPHIC,
    JSONSave,
)

__all__ = [
    "JSONResource",
    "JSONResourceFactory",
    "JSONSave",
    "JSONLoad",
    "OPTION_SERIALIZE_TYPE",
    "OPTION_INDENT",
    "SERIALIZE_TYPE_ALWAYS",
    "SERIALIZE_TYPE_POLYMORPHIC",
]

# Auto-register the ``.json`` extension factory (mirrors json/index.ts).
_extension_map = INSTANCE_FACTORY_REGISTRY.get_extension_to_factory_map()
if "json" not in _extension_map:
    _extension_map["json"] = JSONResourceFactory()
