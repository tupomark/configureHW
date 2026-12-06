"""Translate variant 31 configuration files to TOML."""

import argparse
import sys
from pathlib import Path

from .evaluator import evaluate
from .parser import ConfigError
from .toml_writer import to_toml


def create_parser():
    """Define the input and output file options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", "-i", required=True, type=Path)
    parser.add_argument("--output", "-o", required=True, type=Path)
    return parser


def translate(input_path, output_path):
    """Read, parse and evaluate the source before writing TOML."""
    source = input_path.read_text(encoding="utf-8")
    result = to_toml(evaluate(source))
    output_path.write_text(result, encoding="utf-8")


def main(argv=None):
    """Run the translator and report errors without a traceback."""
    args = create_parser().parse_args(argv)
    try:
        translate(args.input, args.output)
    except (OSError, UnicodeError, ConfigError, RecursionError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
