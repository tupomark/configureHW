"""Validate the grammar and rejected lexical and syntax forms."""

import unittest

from src.parser import ConfigError, parse


class ParserTests(unittest.TestCase):
    """Exercise every grammar production and invalid delimiters."""

    def test_all_constructs(self):
        """Parse declarations, references, comments and nested values."""
        source = """*> header
=begin
ignored { broken syntax
=end
(def count 12);
{ name -> 'text *> =begin'.
  _items -> (@[count], { inner -> (1, 'x'). }, ()).
  empty -> {}.
  =begin
  ignored text
  =end
  def -> ''. }
"""
        tree = parse(source)
        expected = {"declaration", "mapping", "pair", "number", "string",
                    "array", "reference", "start"}
        self.assertEqual({str(t.data) for t in tree.iter_subtrees()},
                         expected)

    def test_bad_syntax(self):
        """Reject invalid numbers, names, quotes and delimiters."""
        invalid = (
            "{ x -> 0. }", "{ x -> 01. }", "{ x -> -1. }",
            "{ x -> 1.5. }", "{ x1 -> 1. }", "{ x -> 1 }",
            "{ x -> (1,). }", "{ x -> (1 2). }", "{ x -> 'x. }",
            "{ x -> \"x\". }", "(def x 1) {}", "{ x -> @[x. }",
            "=begin\nnot closed\n{}", "{} {}", "{} extra", "(1, 2)",
        )
        for source in invalid:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "line .*column"):
                    parse(source)

    def test_empty_and_crlf(self):
        """Accept empty mappings and standalone multiline comments."""
        self.assertEqual(str(parse("{}").data), "start")
        self.assertEqual(str(parse("=begin\r\n=end\r\n{}").data),
                         "start")
