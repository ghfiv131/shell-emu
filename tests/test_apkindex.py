"""Тесты разбора APKINDEX и поиска зависимостей."""

import unittest
from unittest import mock

from tests.fake_index import INDEX_TEXT, make_archive
from depgraph import repository as repo_module
from depgraph.apkindex import (dependency_name, extract_index, index_url,
                               parse_index)
from depgraph.errors import DepgraphError
from depgraph.repository import ApkRepository, load_repository

URL = "https://example.org/alpine/v3.20/main/x86_64"


class ParseTest(unittest.TestCase):
    """Разбор индекса."""

    def test_index_url(self):
        """URL архива строится из URL каталога репозитория."""
        self.assertEqual(index_url(URL + "/"), URL + "/APKINDEX.tar.gz")
        self.assertEqual(index_url(URL + "/APKINDEX.tar.gz"),
                         URL + "/APKINDEX.tar.gz")

    def test_parse(self):
        """Поля P, V, D, p, k разбираются."""
        packages = {p.name: p for p in parse_index(INDEX_TEXT)}
        self.assertEqual(len(packages), 7)
        self.assertEqual(packages["libbar"].version, "2.0-r1")
        self.assertEqual(packages["busybox"].priority, 100)
        self.assertIn("so:libbar.so.1=1.0.0", packages["libbar"].provides)

    def test_dependency_name(self):
        """Ограничения версий отбрасываются, конфликты пропускаются."""
        self.assertEqual(dependency_name("libfoo>=1.0"), "libfoo")
        self.assertEqual(dependency_name("so:libz.so.1"), "so:libz.so.1")
        self.assertIsNone(dependency_name("!old-app"))

    def test_extract(self):
        """Индекс извлекается из архива; мусор - ошибка."""
        self.assertEqual(extract_index(make_archive()), INDEX_TEXT)
        with self.assertRaises(DepgraphError):
            extract_index(b"not a tar.gz")


class RepositoryTest(unittest.TestCase):
    """Поиск пакетов и прямых зависимостей."""

    def setUp(self):
        """Загрузить поддельный индекс без сети."""
        patcher = mock.patch.object(repo_module, "download",
                                    return_value=make_archive())
        self.download = patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = load_repository(URL)

    def test_download_url(self):
        """Скачивается APKINDEX.tar.gz из каталога репозитория."""
        self.download.assert_called_once_with(URL + "/APKINDEX.tar.gz")

    def test_find_version(self):
        """Поиск по версии и ошибки версии/имени."""
        self.assertEqual(self.repo.find("app", "1.0-r0").name, "app")
        self.assertEqual(self.repo.find("app", "latest").version, "1.0-r0")
        with self.assertRaises(DepgraphError) as ctx:
            self.repo.find("app", "9.9-r0")
        self.assertIn("available: 1.0-r0", str(ctx.exception))
        with self.assertRaises(DepgraphError):
            self.repo.find("nope")

    def test_direct_dependencies(self):
        """Зависимости разрешаются через p: с учётом приоритета k:."""
        deps = self.repo.direct_dependencies(self.repo.find("app"))
        names = [name for name, _ in deps]
        self.assertEqual(names, ["libfoo", "musl", "libbar", "busybox"])

    def test_unresolved(self):
        """Зависимость без поставщика помечается None."""
        deps = self.repo.direct_dependencies(self.repo.find("broken"))
        self.assertEqual(deps, [(None, ["so:libmissing.so.1"])])

    def test_empty_repository(self):
        """Пустой индекс - ошибка."""
        with mock.patch.object(repo_module, "download",
                               return_value=make_archive("")):
            with self.assertRaises(DepgraphError):
                load_repository(URL)

    def test_merge_same_package(self):
        """Несколько требований к одному пакету объединяются."""
        repo = ApkRepository(parse_index(
            "P:a\nV:1\nD:b so:libb.so\n\nP:b\nV:1\np:so:libb.so\n"
        ))
        deps = repo.direct_dependencies(repo.find("a"))
        self.assertEqual(deps, [("b", ["b", "so:libb.so"])])


if __name__ == "__main__":
    unittest.main()
