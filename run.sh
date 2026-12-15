#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "${1:-}" = test ]; then
    exec python3 -m unittest discover -s tests -v
fi
exec python3 -m src.main "$@"
