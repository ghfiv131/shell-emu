"""Интерфейс командной строки."""

import argparse
import sys

from depgraph.config import load_config
from depgraph.errors import ConfigError, DepgraphError
from depgraph.graph import build_graph, format_graph
from depgraph.repository import load_repository
from depgraph.testrepo import load_test_repository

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


def dependency_source(config):
    """Вернуть функцию ``имя -> прямые зависимости`` для конфигурации.

    В тестовом режиме граф читается из файла; иначе загружается индекс
    реального репозитория, и для корневого пакета используется заданная
    версия (для остальных - версия из индекса).
    """
    if config.test_mode:
        repository = load_test_repository(config.repository)
        repository.check_package(config.package)
        return repository.dependency_names
    repository = load_repository(config.repository)
    root = repository.find(config.package, config.version)

    def get_dependencies(name):
        """Вернуть имена прямых зависимостей пакета ``name``."""
        package = root if name == root.name else repository.find(name)
        deps = repository.direct_dependencies(package)
        return [dep for dep, _ in deps if dep]

    return get_dependencies


def run(config):
    """Построить и вывести граф зависимостей заданного пакета."""
    graph = build_graph(config.package, dependency_source(config))
    print(format_graph(graph))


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
