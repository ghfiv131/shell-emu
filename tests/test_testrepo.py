"""Тесты тестового репозитория и запуска в тестовом режиме."""

import contextlib
import io
import os
import unittest

from tests import ROOT
from depgraph.cli import main
from depgraph.errors import DepgraphError
from depgraph.testrepo import load_test_repository, parse_test_repository


def run_cli(config_name):
    """Запустить приложение с конфигурацией; вернуть код и вывод."""
    out, err = io.StringIO(), io.StringIO()
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        with contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = main(["-c", f"configs/{config_name}.csv"])
    finally:
        os.chdir(cwd)
    return code, out.getvalue(), err.getvalue()


class ParseTest(unittest.TestCase):
    """Разбор файла описания графа."""

    def test_parse(self):
        """Строки, комментарии, неописанные листья."""
        repo = parse_test_repository("# c\n\nA: B C\nB:\n")
        self.assertEqual(repo.dependency_names("A"), ["B", "C"])
        self.assertEqual(repo.dependency_names("C"), [])
        self.assertEqual(repo.all_packages(), ["A", "B", "C"])

    def test_errors(self):
        """Синтаксис, имя, повтор, отсутствующий пакет."""
        for text in ("A B", "A: b", "a: B", "A: B\nA: C"):
            with self.subTest(text=text):
                with self.assertRaises(DepgraphError):
                    parse_test_repository(text)
        with self.assertRaises(DepgraphError):
            parse_test_repository("A: B").check_package("Z")

    def test_missing_file(self):
        """Отсутствующий файл - ошибка."""
        with self.assertRaises(DepgraphError):
            load_test_repository(os.path.join(ROOT, "nope.txt"))


class CliTest(unittest.TestCase):
    """Запуск приложения на тестовых репозиториях."""

    def test_cycle(self):
        """Цикл выводится."""
        code, out, _ = run_cli("test_cycle")
        self.assertEqual(code, 0)
        self.assertIn("A -> B -> C -> A", out)

    def test_complex(self):
        """Недостижимые пакеты не входят в граф."""
        code, out, _ = run_cli("test_complex")
        self.assertEqual(code, 0)
        self.assertIn("11 packages, 19 edges", out)
        self.assertNotIn("TOOL", out)

    def test_error(self):
        """Ошибка тестового репозитория - код 1."""
        code, _, err = run_cli("errors/test_duplicate")
        self.assertEqual(code, 1)
        self.assertIn("duplicate package", err)


if __name__ == "__main__":
    unittest.main()
