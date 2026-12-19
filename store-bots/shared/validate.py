"""A small JSON Schema checker for the store-bot contracts.

Covers the keywords these schemas use: type, required, properties,
additionalProperties, items, enum, const, minItems, minLength, minimum,
and format uri. Unknown keywords are ignored.
"""

from __future__ import annotations

from pathlib import Path

from shared.runtime import load_json


class SchemaError(ValueError):
    pass


def _type_ok(value: object, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def validate(instance: object, schema: dict, path: str = "$") -> None:
    if "const" in schema and instance != schema["const"]:
        raise SchemaError(f"{path} must be {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        raise SchemaError(f"{path} must be one of {schema['enum']}")

    expected = schema.get("type")
    if isinstance(expected, list):
        if not any(_type_ok(instance, item) for item in expected):
            raise SchemaError(f"{path} must be one of {expected}")
    elif isinstance(expected, str) and not _type_ok(instance, expected):
        raise SchemaError(f"{path} must be {expected}")

    if expected == "object" or (isinstance(instance, dict) and "properties" in schema):
        if not isinstance(instance, dict):
            raise SchemaError(f"{path} must be object")
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in instance:
                raise SchemaError(f"{path}.{key} is required")
        if schema.get("additionalProperties") is False:
            extra = sorted(set(instance) - set(props))
            if extra:
                raise SchemaError(f"{path} has unknown keys {extra}")
        for key, value in instance.items():
            if key in props:
                validate(value, props[key], f"{path}.{key}")

    if expected == "array" or (isinstance(instance, list) and "items" in schema):
        if not isinstance(instance, list):
            raise SchemaError(f"{path} must be array")
        minimum = schema.get("minItems")
        if minimum is not None and len(instance) < minimum:
            raise SchemaError(f"{path} needs at least {minimum} items")
        item_schema = schema.get("items")
        if item_schema:
            for index, item in enumerate(instance):
                validate(item, item_schema, f"{path}[{index}]")

    if expected == "string" and isinstance(instance, str):
        minimum = schema.get("minLength")
        if minimum is not None and len(instance) < minimum:
            raise SchemaError(f"{path} is shorter than {minimum}")
        if schema.get("format") == "uri" and not (
            instance.startswith("https://") or instance.startswith("http://")
        ):
            raise SchemaError(f"{path} must be an http(s) URL")

    if expected in ("number", "integer") and isinstance(instance, (int, float)):
        minimum = schema.get("minimum")
        if minimum is not None and instance < minimum:
            raise SchemaError(f"{path} is below {minimum}")


def validate_schema(instance: object, schema_path: Path) -> None:
    validate(instance, load_json(schema_path))
