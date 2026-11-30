"""Интерфейс командной строки."""

import argparse
import sys

from depgraph.config import load_config
from depgraph.errors import ConfigError, DepgraphError

DEFAULT_CONFIG = "config.csv"
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_CONFIG_ERROR = 2


def build_parser():
    """Создать парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="depgraph",
        description="Визуализатор графа зависимостей пакетов Alpine "
                    "Linux (apk).",
    )
    parser.add_argument(
        "-c", "--config", default=DEFAULT_CONFIG, metavar="PATH",
        help=f"путь к конфигурационному файлу CSV "
             f"(по умолчанию {DEFAULT_CONFIG})",
    )
    return parser


def print_config(config):
    """Вывести все параметры конфигурации в формате ключ=значение."""
    for key, value in config.items():
        print(f"{key}={value}")


def run(config):
    """Выполнить основную работу приложения с конфигурацией."""
    print_config(config)


def main(argv=None):
    """Точка входа: загрузить конфигурацию и запустить приложение."""
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"depgraph: configuration error in {args.config}:",
              file=sys.stderr)
        for error in exc.errors:
            print(f"  - {error}", file=sys.stderr)
        return EXIT_CONFIG_ERROR
    try:
        run(config)
    except DepgraphError as exc:
        print(f"depgraph: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK
