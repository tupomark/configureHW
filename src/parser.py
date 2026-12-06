"""Parse the formal variant 31 grammar with Lark's LALR parser."""

from pathlib import Path

from lark import Lark, UnexpectedInput


class ConfigError(ValueError):
    """Report a configuration error with its source location."""


GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark.open(
    str(GRAMMAR), parser="lalr", propagate_positions=True,
    maybe_placeholders=False,
)


def parse(source):
    """Return the syntax tree or raise a readable syntax error."""
    try:
        return PARSER.parse(source)
    except UnexpectedInput as error:
        line = error.line
        column = error.column
        context = error.get_context(source).strip()
        raise ConfigError(
            f"Syntax error at line {line}, column {column}:\n{context}"
        ) from error
