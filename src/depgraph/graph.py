"""Построение графа зависимостей обходом в глубину без рекурсии."""

from dataclasses import dataclass, field
from typing import Dict, List

WHITE, GRAY, BLACK = "white", "gray", "black"
_END = object()


@dataclass
class DependencyGraph:
    """Граф зависимостей, достижимых из корневого пакета.

    :ivar root: корневой пакет.
    :ivar edges: список смежности в порядке обхода DFS.
    :ivar cycles: найденные циклы, каждый - путь вида ``[A, B, A]``.
    """

    root: str
    edges: Dict[str, List[str]] = field(default_factory=dict)
    cycles: List[List[str]] = field(default_factory=list)

    @property
    def edge_count(self):
        """Число рёбер графа."""
        return sum(len(targets) for targets in self.edges.values())


def build_graph(root, get_neighbors):
    """Построить граф обходом в глубину (DFS) с явным стеком.

    Рекурсия не используется: стек хранит пары ``(вершина, итератор
    по её соседям)``. Вершины раскрашиваются: белая - не посещена,
    серая - в текущем пути обхода, чёрная - обработана. Ребро в серую
    вершину означает цикл; такая вершина повторно не раскрывается,
    поэтому циклические зависимости не приводят к зацикливанию.

    :param root: начальная вершина.
    :param get_neighbors: функция ``vertex -> список соседей``.
    :return: :class:`DependencyGraph`.
    """
    graph = DependencyGraph(root)
    color = {root: GRAY}
    graph.edges[root] = list(get_neighbors(root))
    stack = [(root, iter(graph.edges[root]))]
    while stack:
        vertex, neighbors = stack[-1]
        neighbor = next(neighbors, _END)
        if neighbor is _END:
            color[vertex] = BLACK
            stack.pop()
            continue
        state = color.get(neighbor, WHITE)
        if state == GRAY:
            path = [frame[0] for frame in stack]
            graph.cycles.append(path[path.index(neighbor):] + [neighbor])
        elif state == WHITE:
            color[neighbor] = GRAY
            graph.edges[neighbor] = list(get_neighbors(neighbor))
            stack.append((neighbor, iter(graph.edges[neighbor])))
    return graph


def format_graph(graph, title="Dependency graph", arrow="->"):
    """Вернуть текстовое представление графа и найденных циклов.

    :param arrow: ``->`` - «зависит от», ``<-`` - «требуется для».
    """
    lines = [f"{title} of {graph.root} ({len(graph.edges)} packages, "
             f"{graph.edge_count} edges):"]
    width = max(len(vertex) for vertex in graph.edges)
    for vertex, targets in graph.edges.items():
        shown = ", ".join(targets) if targets else "(none)"
        lines.append(f"  {vertex:<{width}} {arrow} {shown}")
    if graph.cycles:
        lines.append(f"Cycles found ({len(graph.cycles)}):")
        lines += [f"  {f' {arrow} '.join(cycle)}" for cycle in graph.cycles]
    else:
        lines.append("Cycles found: none")
    return "\n".join(lines)


def format_dependents(graph):
    """Вернуть список всех пакетов графа, кроме корня (по алфавиту)."""
    others = sorted(vertex for vertex in graph.edges if vertex != graph.root)
    shown = ", ".join(others) if others else "(none)"
    return f"Packages that depend on {graph.root} ({len(others)}): {shown}"
