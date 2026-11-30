"""Интерфейс командной строки."""

import argparse
import os
import sys

from depgraph.config import load_config
from depgraph.errors import ConfigError, DepgraphError
from depgraph.graph import build_graph, format_summary
from depgraph.plantuml import render_svg, save, to_plantuml
from depgraph.sources import (forward_source, open_repository,
                              reverse_source)

DEFAULT_CONFIG = "config.csv"
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_CONFIG_ERROR = 2
PUML_EXTENSION = ".puml"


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


def build(config):
    """Построить граф прямых или обратных зависимостей."""
    repository = open_repository(config)
    if config.reverse:
        source = reverse_source(repository)
    else:
        source = forward_source(repository, config)
    return build_graph(config.package, source)


def run(config):
    """Построить граф, вывести его на PlantUML и сохранить SVG."""
    graph = build(config)
    text = to_plantuml(graph, reverse=config.reverse)
    print(text, end="")
    puml_path = os.path.splitext(config.output)[0] + PUML_EXTENSION
    save(puml_path, text)
    save(config.output, render_svg(text, config.plantuml_server))
    print(format_summary(graph, reverse=config.reverse))
    print(f"Saved PlantUML: {puml_path}")
    print(f"Saved SVG:      {config.output}")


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
