"""Non-recursive BFS and dependency-first ordering."""
from collections import deque
from pathlib import Path
import re


def test_repository(path):
    """Read uppercase package graph from a text file."""
    graph = {}
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        name, sep, children = line.partition(":")
        name = name.strip()
        deps = children.split()
        if not sep or not all(re.fullmatch(r"[A-Z]+", n)
                              for n in [name, *deps]) or name in graph:
            raise ValueError(f"Invalid test graph line {number}")
        graph[name] = list(dict.fromkeys(deps))
    for name in {d for deps in graph.values() for d in deps}:
        graph.setdefault(name, [])
    return graph


def build_graph(root, neighbors):
    """BFS with queue; preserve back edges but visit each vertex once."""
    graph = {}
    queue = deque([root])
    seen = {root}
    while queue:
        node = queue.popleft()
        graph[node] = list(dict.fromkeys(neighbors(node)))
        for dep in graph[node]:
            if dep not in seen:
                seen.add(dep)
                queue.append(dep)
    return graph
