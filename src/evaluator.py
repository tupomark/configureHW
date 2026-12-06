"""Evaluate syntax trees, resolving constants during translation."""

from .parser import ConfigError, parse

MAX_INTEGER = (1 << 63) - 1
MAX_INTEGER_TEXT = str(MAX_INTEGER)


def fail(node, message):
    """Raise a semantic error at the location of a syntax tree node."""
    raise ConfigError(
        f"Semantic error at line {node.meta.line}, "
        f"column {node.meta.column}: {message}"
    )


def number(node):
    """Convert a positive decimal literal within TOML's integer range."""
    literal = str(node.children[0])
    if len(literal) > len(MAX_INTEGER_TEXT):
        fail(node, "integer exceeds TOML signed 64-bit range")
    value = int(literal)
    if value > MAX_INTEGER:
        fail(node, "integer exceeds TOML signed 64-bit range")
    return value


class Evaluator:
    """Resolve declarations and recursively evaluate configuration values."""

    def __init__(self):
        """Create a fresh constant environment for each document."""
        self.constants = {}

    def reference(self, node):
        """Look up an earlier declaration and reject unknown constants."""
        name = str(node.children[0])
        if name not in self.constants:
            fail(node, f"undefined constant {name!r}")
        return self.constants[name]

    def mapping(self, node):
        """Evaluate dictionary entries and reject duplicate keys."""
        result = {}
        for pair in node.children:
            name, value = pair.children
            name = str(name)
            if name in result:
                fail(pair, f"duplicate key {name!r}")
            result[name] = self.value(value)
        return result

    def value(self, node):
        """Evaluate one scalar, collection or constant reference."""
        handlers = {
            "number": number,
            "string": lambda item: str(item.children[0])[1:-1],
            "array": lambda item: [self.value(x) for x in item.children],
            "mapping": self.mapping,
            "reference": self.reference,
        }
        return handlers[str(node.data)](node)

    def declare(self, node):
        """Evaluate a declaration once and retain the resolved value."""
        name, value = node.children
        name = str(name)
        if name in self.constants:
            fail(node, f"duplicate constant {name!r}")
        self.constants[name] = self.value(value)

    def document(self, tree):
        """Evaluate declarations in source order and return the root table."""
        for declaration in tree.children[:-1]:
            self.declare(declaration)
        return self.mapping(tree.children[-1])


def evaluate(source):
    """Parse and evaluate a complete document into Python values."""
    return Evaluator().document(parse(source))
