"""Интерфейс командной строки."""

import argparse
import sys

from depgraph.config import load_config
from depgraph.errors import ConfigError, DepgraphError
from depgraph.repository import load_repository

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


def print_direct_dependencies(package, dependencies):
    """Вывести прямые зависимости пакета и требования, которые их дали."""
    print(f"Direct dependencies of {package.name} {package.version} "
          f"({len(dependencies)}):")
    for name, tokens in dependencies:
        shown = name if name else "(not found)"
        print(f"  {shown:<24} <- {', '.join(tokens)}")


def run(config):
    """Выполнить основную работу приложения с конфигурацией."""
    if config.test_mode:
        raise DepgraphError("test repository mode is not implemented yet")
    repository = load_repository(config.repository)
    package = repository.find(config.package, config.version)
    print_direct_dependencies(
        package, repository.direct_dependencies(package)
    )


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
