"""Тесты загрузки и проверки конфигурации."""

import os
import tempfile
import unittest

from tests import ROOT
from depgraph.config import load_config
from depgraph.errors import ConfigError

VALID = {
    "package": "curl",
    "repository": "https://dl-cdn.alpinelinux.org/alpine/v3.20/main/x86_64",
    "test_mode": "false",
    "version": "8.14.1-r2",
    "output": "graph.svg",
}


def write_csv(folder, params, header="key,value"):
    """Записать конфигурацию ``params`` в CSV и вернуть путь."""
    path = os.path.join(folder, "config.csv")
    lines = [header] + [f"{key},{value}" for key, value in params.items()]
    with open(path, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    return path


class ConfigTest(unittest.TestCase):
    """Проверка параметров конфигурации."""

    def setUp(self):
        """Создать временный каталог."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def load(self, **changes):
        """Загрузить конфигурацию VALID с изменениями ``changes``."""
        return load_config(write_csv(self.tmp.name, {**VALID, **changes}))

    def errors(self, **changes):
        """Вернуть список ошибок для конфигурации с ``changes``."""
        with self.assertRaises(ConfigError) as ctx:
            self.load(**changes)
        return ctx.exception.errors

    def test_valid(self):
        """Корректная конфигурация загружается."""
        config = self.load()
        self.assertEqual(config.package, "curl")
        self.assertFalse(config.test_mode)
        self.assertIn(("test_mode", "false"), config.items())

    def test_test_mode(self):
        """В тестовом режиме имя - заглавные буквы, репозиторий - файл."""
        repo = os.path.join(ROOT, "testrepos", "simple.txt")
        config = self.load(package="A", repository=repo, test_mode="yes")
        self.assertTrue(config.test_mode)

    def test_invalid_values(self):
        """Неверное значение каждого параметра даёт свою ошибку."""
        cases = {
            "package": "bad name!",
            "repository": "ftp://host/repo",
            "test_mode": "maybe",
            "version": "v1",
            "output": "graph.png",
        }
        for key, value in cases.items():
            with self.subTest(key=key):
                errors = self.errors(**{key: value})
                self.assertEqual(len(errors), 1)
                self.assertTrue(errors[0].startswith(key))

    def test_test_mode_checks(self):
        """Тестовый режим: имя не из заглавных букв, нет файла."""
        errors = self.errors(test_mode="true", repository="nope.txt")
        self.assertEqual(len(errors), 2)

    def test_empty_and_missing(self):
        """Пустые и отсутствующие параметры."""
        self.assertEqual(len(self.errors(version="", output="")), 2)
        path = write_csv(self.tmp.name, {"package": "curl"})
        with self.assertRaises(ConfigError) as ctx:
            load_config(path)
        self.assertEqual(len(ctx.exception.errors), 4)

    def test_output_directory(self):
        """Каталог для файла изображения должен существовать."""
        errors = self.errors(output="no/such/dir/g.svg")
        self.assertIn("does not exist", errors[0])

    def test_structure_errors(self):
        """Нет заголовка, нет файла, повтор параметра."""
        with self.assertRaises(ConfigError):
            load_config(write_csv(self.tmp.name, VALID, header="a,b"))
        with self.assertRaises(ConfigError):
            load_config(os.path.join(self.tmp.name, "missing.csv"))
        path = write_csv(self.tmp.name, VALID)
        with open(path, "a", encoding="utf-8") as file:
            file.write("package,git\n")
        with self.assertRaises(ConfigError) as ctx:
            load_config(path)
        self.assertIn("duplicate", ctx.exception.errors[0])


if __name__ == "__main__":
    unittest.main()
