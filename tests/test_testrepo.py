"""Тесты тестового репозитория и запуска в тестовом режиме."""

import contextlib
import io
import os
import unittest
from unittest import mock

from tests import ROOT
from depgraph import plantuml
from depgraph.cli import main
from depgraph.errors import DepgraphError
from depgraph.testrepo import load_test_repository, parse_test_repository


FAKE_SVG = b'<svg xmlns="http://www.w3.org/2000/svg"/>'


def run_cli(config_path):
    """Запустить приложение без сети; вернуть код, stdout и stderr.

    :param config_path: путь к CSV; относительный путь без расширения
        считается именем файла в каталоге ``configs``.
    """
    if not os.path.isabs(config_path):
        config_path = f"configs/{config_path}.csv"
    out, err = io.StringIO(), io.StringIO()
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        with contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err), \
                mock.patch.object(plantuml, "download",
                                  return_value=FAKE_SVG):
            code = main(["-c", config_path])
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
        self.assertIn("cycle: A -> B -> C -> A", out)

    def test_complex(self):
        """Недостижимые пакеты не входят в граф."""
        code, out, _ = run_cli("test_complex")
        self.assertEqual(code, 0)
        self.assertIn("11 packages, 19 edges, 0 cycles", out)
        self.assertNotIn('"TOOL"', out)

    def test_error(self):
        """Ошибка тестового репозитория - код 1."""
        code, _, err = run_cli("errors/test_duplicate")
        self.assertEqual(code, 1)
        self.assertIn("duplicate package", err)


if __name__ == "__main__":
    unittest.main()
