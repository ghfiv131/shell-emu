"""Сравнение рёбер графа apk dot (Graphviz) и depgraph (PlantUML).

Использование: python3 compare_edges.py APK.dot DEPGRAPH.puml
Имена пакетов из apk dot приводятся к виду без версии
(``curl-8.14.1-r2`` -> ``curl``).
"""

import re
import sys

DOT_EDGE_RE = re.compile(r'"([^"]+)"\s*->\s*"([^"]+)"')
VERSIONED_RE = re.compile(r"^(.+?)-(\d[^-]*-r\d+)$")
PUML_NODE_RE = re.compile(r'^rectangle "([^"]+)" as (\w+)')
PUML_EDGE_RE = re.compile(r"^(\w+) -(?:\[[^\]]*\])?-> (\w+)$")
EXPECTED_ARGS = 3


def strip_version(name):
    """Убрать версию из имени узла apk dot."""
    match = VERSIONED_RE.match(name)
    return match.group(1) if match else name


def dot_edges(text):
    """Вернуть множество рёбер из вывода apk dot."""
    return {(strip_version(a), strip_version(b))
            for a, b in DOT_EDGE_RE.findall(text)}


def puml_edges(text):
    """Вернуть множество рёбер из диаграммы PlantUML depgraph."""
    names, edges = {}, set()
    for line in text.splitlines():
        node = PUML_NODE_RE.match(line)
        if node:
            names[node.group(2)] = node.group(1)
        edge = PUML_EDGE_RE.match(line)
        if edge:
            edges.add((names[edge.group(1)], names[edge.group(2)]))
    return edges


def report(title, edges):
    """Вывести заголовок и отсортированный список рёбер."""
    print(f"{title} ({len(edges)}):")
    for source, target in sorted(edges):
        print(f"  {source} -> {target}")


def main(argv):
    """Сравнить два файла и вывести совпадения и расхождения."""
    if len(argv) != EXPECTED_ARGS:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as file:
        apk = dot_edges(file.read())
    with open(argv[2], encoding="utf-8") as file:
        ours = puml_edges(file.read())
    print(f"Common edges: {len(apk & ours)}")
    report("Only in apk dot", apk - ours)
    report("Only in depgraph", ours - apk)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
