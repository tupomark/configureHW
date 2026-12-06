"""Verify TOML semantics independently and exercise the file-based CLI."""

import contextlib
import io
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from src.evaluator import evaluate
from src.main import main
from src.toml_writer import encode_value, to_toml

ROOT = Path(__file__).resolve().parent.parent


def invoke(source, target):
    """Launch the actual CLI and return its exit status and diagnostics."""
    return subprocess.run(
        [sys.executable, "-m", "src.main", "-i", str(source),
         "-o", str(target)], cwd=ROOT, capture_output=True, text=True,
        check=False,
    )


class TranslationTests(unittest.TestCase):
    """Compare produced TOML with independent expected Python structures."""

    def test_round_trip(self):
        """Preserve nested mixed arrays, empty values and special strings."""
        source = """(def a (1, 'q"\\x', {}, ()));
{ values -> @[a]. blank -> ''. text -> '*> =begin'.
  tab -> 'a\tb'. nested -> { inner -> (2, { a -> 'b'. }). }. }
"""
        expected = {"values": [1, 'q"\\x', {}, []], "blank": "",
                    "text": "*> =begin", "tab": "a\tb",
                    "nested": {"inner": [2, {"a": "b"}]}}
        self.assertEqual(tomllib.loads(to_toml(evaluate(source))), expected)
        self.assertEqual(tomllib.loads(to_toml(evaluate("{}"))), {})
        self.assertEqual(tomllib.loads(to_toml({"x": "\x7f\x00"})),
                         {"x": "\x7f\x00"})

    def test_server_example(self):
        """Verify the complete web-service configuration."""
        expected = {
            "service": {"name": "gateway", "port": 8080,
                        "allowed_hosts": ["localhost", "api.example.org"]},
            "database": {"host": "db.example.org", "port": 5432,
                         "pool_size": 12},
            "health": {"path": "/health", "retries": [1, 2, 5]},
        }
        self.check_example("server", expected)

    def test_warehouse_example(self):
        """Verify the inventory example, including an array of tables."""
        expected = {
            "warehouse": "Central", "zones": ["north", "south"],
            "items": [{"sku": "BOX-A", "stock": 30, "bins": [1, 2]},
                      {"sku": "BOX-B", "stock": 120, "bins": [3, 4]}],
            "limits": {"max_stock": 120, "note": "Keep *> labels"},
        }
        self.check_example("warehouse", expected)

    def check_example(self, name, expected):
        """Compile an example and parse its output using Python tomllib."""
        source = ROOT / "examples" / f"{name}.cfg"
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "result.toml"
            result = invoke(source, output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(tomllib.loads(output.read_text("utf-8")),
                             expected)

    def test_errors_leave_output_unchanged(self):
        """Report syntax and semantic errors before overwriting output."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.cfg"
            output = Path(folder) / "result.toml"
            for text in ("{ x -> 0. }", "{ x -> @[unknown]. }"):
                source.write_text(text, encoding="utf-8")
                output.write_text("old", encoding="utf-8")
                result = invoke(source, output)
                self.assertEqual(result.returncode, 1)
                self.assertIn("line", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(output.read_text("utf-8"), "old")

    def test_missing_input(self):
        """Report a missing input file with a nonzero exit status."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "absent.cfg"
            output = Path(folder) / "result.toml"
            result = invoke(source, output)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Error:", result.stderr)
            self.assertFalse(output.exists())

    def test_shell_and_long_options(self):
        """Use the documented shell launcher and named file options."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "input file.cfg"
            output = Path(folder) / "output file.toml"
            source.write_text("{ _ -> 'Привет'. }", encoding="utf-8")
            result = subprocess.run(
                [str(ROOT / "run.sh"), "--input", str(source),
                 "--output", str(output)], cwd=folder, capture_output=True,
                text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(tomllib.loads(output.read_text("utf-8")),
                             {"_": "Привет"})

    def test_required_options(self):
        """Reject omitted input and output keys with usage diagnostics."""
        for args in ([], ["--input", "input.cfg"],
                     ["--output", "output.toml"]):
            result = subprocess.run(
                [sys.executable, "-m", "src.main", *args], cwd=ROOT,
                capture_output=True, text=True, check=False,
            )
            with self.subTest(args=args):
                self.assertEqual(result.returncode, 2)
                self.assertIn("required", result.stderr)

    def test_constant_declarations_not_emitted(self):
        """Emit evaluated values only, including nested constant aliases."""
        source = """(def n 11);
(def arr (@[n], (3, 4), { a -> @[n]. }));
(def obj { data -> @[arr]. });
{ result -> @[obj]. }
"""
        expected = {"result": {"data": [11, [3, 4], {"a": 11}]}}
        self.assertEqual(tomllib.loads(to_toml(evaluate(source))), expected)

    def test_direct_cli_errors(self):
        """Report unreadable UTF-8 and an invalid output destination."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.cfg"
            output = Path(folder) / "result.toml"
            source.write_bytes(b"\xff")
            args = ["-i", str(source), "-o", str(output)]
            with contextlib.redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(main(args), 1)
            self.assertIn("Error:", stderr.getvalue())
            self.assertFalse(output.exists())
            source.write_text("{}", encoding="utf-8")
            args[-1] = str(Path(folder) / "missing" / "result.toml")
            with contextlib.redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(main(args), 1)
            self.assertIn("Error:", stderr.getvalue())
            args[-1] = str(output)
            self.assertEqual(main(args), 0)
            self.assertEqual(tomllib.loads(output.read_text("utf-8")), {})

    def test_unsupported_value(self):
        """Reject values that cannot arise from the source grammar."""
        with self.assertRaises(TypeError):
            encode_value(None)
