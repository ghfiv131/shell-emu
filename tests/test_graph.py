"""Тесты построения графа зависимостей."""

import sys
import unittest

from tests import ROOT  # noqa: F401
from depgraph.graph import build_graph, format_graph

LONG_CHAIN = 50_000


def neighbors(edges):
    """Вернуть функцию соседей для словаря ``edges``."""
    return lambda vertex: edges.get(vertex, [])


class BuildGraphTest(unittest.TestCase):
    """Обход в глубину без рекурсии."""

    def test_diamond(self):
        """Общая зависимость посещается один раз, порядок - DFS."""
        edges = {"A": ["B", "C"], "B": ["D"], "C": ["D"]}
        graph = build_graph("A", neighbors(edges))
        self.assertEqual(list(graph.edges), ["A", "B", "D", "C"])
        self.assertEqual(graph.edge_count, 4)
        self.assertEqual(graph.cycles, [])

    def test_cycle(self):
        """Цикл обнаруживается, обход завершается."""
        edges = {"A": ["B"], "B": ["C"], "C": ["A"]}
        graph = build_graph("A", neighbors(edges))
        self.assertEqual(graph.cycles, [["A", "B", "C", "A"]])

    def test_self_loop(self):
        """Петля - цикл из одной вершины."""
        graph = build_graph("A", neighbors({"A": ["A"]}))
        self.assertEqual(graph.cycles, [["A", "A"]])

    def test_cross_edge_is_not_cycle(self):
        """Ребро в уже обработанную вершину - не цикл."""
        edges = {"A": ["B", "C"], "B": [], "C": ["B"]}
        self.assertEqual(build_graph("A", neighbors(edges)).cycles, [])

    def test_unreachable_excluded(self):
        """Недостижимые вершины не попадают в граф."""
        edges = {"A": ["B"], "X": ["A"]}
        self.assertNotIn("X", build_graph("A", neighbors(edges)).edges)

    def test_no_recursion(self):
        """Цепочка длиннее предела рекурсии обрабатывается."""
        self.assertGreater(LONG_CHAIN, sys.getrecursionlimit())
        graph = build_graph(0, lambda v: [v + 1] if v < LONG_CHAIN else [])
        self.assertEqual(len(graph.edges), LONG_CHAIN + 1)

    def test_format(self):
        """Текстовый вывод содержит рёбра и циклы."""
        text = format_graph(build_graph("A", neighbors({"A": ["A", "B"]})))
        self.assertIn("A -> A, B", text)
        self.assertIn("B -> (none)", text)
        self.assertIn("Cycles found (1):", text)


if __name__ == "__main__":
    unittest.main()
