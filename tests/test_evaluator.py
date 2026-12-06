"""Test constant resolution, nested values and semantic errors."""

import unittest

from src.evaluator import MAX_INTEGER, evaluate
from src.parser import ConfigError


class EvaluatorTests(unittest.TestCase):
    """Exercise recursive evaluation and source-order constant binding."""

    def test_constants_and_nesting(self):
        """Resolve scalars, arrays, dictionaries and chained references."""
        source = """(def base 12);
(def items (@[base], 'hello', { nested -> @[base]. }));
(def alias @[items]);
(def table { inside -> @[alias]. });
{ list -> @[items]. again -> @[alias]. table -> @[table]. }
"""
        items = [12, "hello", {"nested": 12}]
        expected = {"list": items, "again": items,
                    "table": {"inside": items}}
        self.assertEqual(evaluate(source), expected)

    def test_semantic_errors(self):
        """Reject forward, self, missing and duplicate declarations."""
        invalid = (
            ("{ x -> @[missing]. }", "undefined constant"),
            ("(def x @[y]); (def y 1); {}", "undefined constant"),
            ("(def x @[x]); {}", "undefined constant"),
            ("(def x 1); (def x 2); {}", "duplicate constant"),
            ("{ x -> 1. x -> 2. }", "duplicate key"),
            ("{ x -> { y -> 1. y -> 2. }. }", "duplicate key"),
        )
        for source, message in invalid:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, message):
                    evaluate(source)

    def test_integer_limits(self):
        """Keep the maximum TOML integer and reject larger literals."""
        self.assertEqual(evaluate(f"{{ x -> {MAX_INTEGER}. }}"),
                         {"x": MAX_INTEGER})
        for literal in (str(MAX_INTEGER + 1), "9" * 5000):
            with self.assertRaisesRegex(ConfigError, "64-bit"):
                evaluate(f"{{ x -> {literal}. }}")

    def test_scope_and_empty_values(self):
        """Keep environments isolated and preserve empty collections."""
        source = "(def x 1); { a -> (). b -> {}. c -> ''. d -> @[x]. }"
        self.assertEqual(evaluate(source), {"a": [], "b": {}, "c": "", "d": 1})
        with self.assertRaises(ConfigError):
            evaluate("{ x -> @[x]. }")
