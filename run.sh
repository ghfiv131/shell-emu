#!/usr/bin/env sh
# Запуск:        ./run.sh [-c config.csv]
# Запуск тестов: ./run.sh test
ROOT="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
if [ "$1" = "test" ]; then
    exec python3 -m unittest discover -s "$ROOT/tests" -t "$ROOT" -v
fi
exec python3 -m depgraph "$@"
