"""Command line interface."""
import argparse
from dataclasses import asdict
import sys
import xml.etree.ElementTree as ET

from src.config import load_config
from src.graph import build_graph, load_order, test_repository
from src.maven import MavenRepository
from src.visual import ascii_tree, mermaid


def source(config):
    """Choose test graph or Maven repository."""
    if config.test_mode:
        graph = test_repository(config.repository)
        if config.package not in graph:
            raise ValueError(f"Unknown package: {config.package}")
        return config.package, graph.__getitem__
    root = f"{config.package}:{config.version}"
    return root, MavenRepository(config.repository).neighbors


def execute(config, mode):
    """Run requested stage."""
    if mode == "config":
        for key, value in asdict(config).items():
            print(f"{key}={value}")
        return
    root, neighbors = source(config)
    if mode == "direct":
        print("\n".join(neighbors(root)) or "No dependencies")
        return
    graph = build_graph(root, neighbors)
    if mode == "graph":
        for node, deps in graph.items():
            print(f"{node}: {' '.join(deps)}")
    elif mode == "order":
        order, blocked = load_order(graph)
        print(" -> ".join(order) or "No loadable packages")
        if blocked:
            print("Cycle or blocked by cycle: " + ", ".join(blocked))
    else:
        print(mermaid(graph))
        if config.ascii_tree:
            print("\nASCII tree:\n" + ascii_tree(root, graph))


def main(argv=None):
    """Read configuration and handle errors."""
    parser = argparse.ArgumentParser(description="Maven dependency graph")
    parser.add_argument("-c", "--config", default="configs/junit.toml")
    parser.add_argument("--mode", choices=("config", "direct", "graph",
                                          "order", "visual"), default="visual")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except (OSError, ValueError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 2
    try:
        execute(config, args.mode)
    except (OSError, ValueError, ET.ParseError) as error:
        print(f"Dependency error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
