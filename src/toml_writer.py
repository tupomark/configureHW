"""Serialize evaluated values to valid TOML without losing nesting."""

import json


def encode_string(value):
    """Quote a TOML basic string, including backslashes and controls."""
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007F")


def encode_value(value):
    """Serialize one supported value as a TOML inline expression."""
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return encode_string(value)
    if isinstance(value, list):
        return "[" + ", ".join(map(encode_value, value)) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(encode_pairs(value)) + "}"
    raise TypeError(f"Unsupported value: {type(value).__name__}")


def encode_pairs(mapping):
    """Serialize dictionary entries with TOML-safe quoted keys."""
    return [f"{encode_string(key)} = {encode_value(value)}"
            for key, value in mapping.items()]


def to_toml(mapping):
    """Write a root table using one assignment per line."""
    return "".join(f"{pair}\n" for pair in encode_pairs(mapping))
