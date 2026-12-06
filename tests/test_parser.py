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
            "(defx 1); {}", "(def x1); {}", "(def _x2); {}",
            "(def x 1); { a -> @[x1]. }", "{}\n=end",
            "{ x -> (1,,2). }", "{ x -> { y -> 1 }. }",
            "{ x -> (+1). }", "{ x -> (1, 02). }",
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

    def test_names_and_comment_boundaries(self):
        """Keep valid ASCII names and distinguish comments from strings."""
        source = """(def def 17);
(def _Upper @[def]);
{
    def -> @[_Upper]. *> inline comment
    _ -> 'literal *> =begin =end @[def]'.
    x -> (
        =begin
        tokens that would otherwise be invalid
        =end
        1, (2, 3), { inner -> 4. }
    ).
}
"""
        tree = parse(source)
        self.assertEqual(str(tree.data), "start")
        self.assertEqual(len(list(tree.find_data("declaration"))), 2)
        self.assertEqual(len(list(tree.find_data("reference"))), 2)
        for invalid in ("{ имя -> 1. }", "{ x-y -> 1. }",
                        "{ x -> @[x2]. }", "{ x -> (0). }"):
            with self.subTest(source=invalid):
                with self.assertRaises(ConfigError):
                    parse(invalid)
