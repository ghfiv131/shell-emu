"""Тесты режима обратных зависимостей."""

import unittest
from unittest import mock

from tests.fake_index import make_archive
from tests.test_testrepo import run_cli
from depgraph import repository as repo_module
from depgraph.graph import build_graph, format_dependents
from depgraph.repository import load_repository
from depgraph.sources import reverse_index, reverse_source
from depgraph.testrepo import parse_test_repository


class ReverseTestRepoTest(unittest.TestCase):
    """Обратные зависимости в тестовом репозитории."""

    def setUp(self):
        """Ромб A -> B, C -> D и недостижимый E -> B."""
        self.repo = parse_test_repository("A: B C\nB: D\nC: D\nE: B\n")

    def test_index(self):
        """Обратный индекс: кто напрямую зависит от пакета."""
        index = reverse_index(self.repo)
        self.assertEqual(sorted(index["D"]), ["B", "C"])
        self.assertEqual(sorted(index["B"]), ["A", "E"])

    def test_transitive(self):
        """Транзитивные обратные зависимости тем же DFS."""
        graph = build_graph("D", reverse_source(self.repo))
        self.assertEqual(sorted(graph.edges), ["A", "B", "C", "D", "E"])
        self.assertIn("(4): A, B, C, E", format_dependents(graph))

    def test_nothing_depends(self):
        """Корневой пакет: от него никто не зависит."""
        graph = build_graph("A", reverse_source(self.repo))
        self.assertIn("(0): (none)", format_dependents(graph))

    def test_cycle(self):
        """Цикл в обратном графе обнаруживается."""
        repo = parse_test_repository("A: B\nB: A\n")
        graph = build_graph("A", reverse_source(repo))
        self.assertEqual(graph.cycles, [["A", "B", "A"]])


class ReverseApkTest(unittest.TestCase):
    """Обратные зависимости в репозитории apk (без сети)."""

    def test_reverse(self):
        """От libfoo зависят libbar и (напрямую и через libbar) app."""
        with mock.patch.object(repo_module, "download",
                               return_value=make_archive()):
            repo = load_repository("https://example.org/repo")
        graph = build_graph("libfoo", reverse_source(repo))
        self.assertEqual(sorted(graph.edges), ["app", "libbar", "libfoo"])


class ReverseCliTest(unittest.TestCase):
    """Запуск в режиме reverse."""

    def test_cli(self):
        """Вывод обратного графа и списка зависящих пакетов."""
        code, out, _ = run_cli("reverse_complex")
        self.assertEqual(code, 0)
        self.assertIn("Reverse dependencies of ZLIB", out)
        self.assertIn("(5): APP, GFX, NET, PNG, UI", out)

    def test_bad_value(self):
        """Неверное значение reverse - ошибка конфигурации."""
        code, _, err = run_cli("errors/test_reverse_bad")
        self.assertEqual(code, 2)
        self.assertIn("reverse:", err)


if __name__ == "__main__":
    unittest.main()
