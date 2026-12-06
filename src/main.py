"""Command-line demonstration of constant evaluation."""

import argparse
import sys
from pathlib import Path

from .evaluator import evaluate
from .parser import ConfigError


def main(argv=None):
    """Read a source file and display the evaluated configuration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", "-i", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        print(evaluate(args.input.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, ConfigError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
