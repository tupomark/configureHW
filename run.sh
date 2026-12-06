#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
if [ "${1:-}" = test ]; then
    cd "$ROOT"
    exec python3 -m unittest discover -s tests -v
fi
exec python3 -m src.main "$@"
