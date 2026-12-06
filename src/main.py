"""Command-line demonstration of the parser at the grammar stage."""

import argparse
import sys
from pathlib import Path

from .parser import ConfigError, parse


def main(argv=None):
    """Read a source file and display the parsed syntax tree."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", "-i", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        print(parse(args.input.read_text(encoding="utf-8")).pretty())
    except (OSError, UnicodeError, ConfigError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
