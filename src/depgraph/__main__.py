"""Точка входа: ``python -m depgraph``."""

import os
import sys

from depgraph.cli import main

if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        # Вывод обрезан (например, "| head"): завершаемся без трассировки.
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        sys.exit(1)
