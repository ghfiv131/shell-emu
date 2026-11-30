"""Тестовый репозиторий: файл описания графа зависимостей.

Формат: по одному пакету в строке, ``<ПАКЕТ>: <ЗАВИСИМОСТЬ> ...``.
Имена пакетов - заглавные латинские буквы. Пустые строки и строки,
начинающиеся с ``#``, пропускаются. Пакет, на который есть ссылка, но
который не описан отдельной строкой, считается пакетом без зависимостей.
"""

import re

from depgraph.errors import DepgraphError

NAME_RE = re.compile(r"^[A-Z]+$")
COMMENT_PREFIX = "#"
SEPARATOR = ":"


class TestRepository:
    """Граф тестового репозитория в памяти."""

    __test__ = False

    def __init__(self, packages):
        """Создать репозиторий из словаря ``пакет -> [зависимости]``."""
        self.packages = packages

    def check_package(self, name):
        """Проверить, что пакет ``name`` описан в репозитории."""
        if name not in self.all_packages():
            raise DepgraphError(
                f"package {name!r} not found in test repository"
            )

    def dependency_names(self, name):
        """Вернуть прямые зависимости пакета ``name``."""
        return list(self.packages.get(name, []))

    def all_packages(self):
        """Вернуть имена всех пакетов, включая упомянутые в зависимостях."""
        names = dict.fromkeys(self.packages)
        for deps in self.packages.values():
            names.update(dict.fromkeys(deps))
        return list(names)


def _parse_line(line, number):
    """Разобрать строку ``line``; вернуть ``(пакет, [зависимости])``."""
    name, sep, rest = line.partition(SEPARATOR)
    if not sep:
        raise DepgraphError(f"line {number}: expected 'NAME: DEPS...'")
    name, deps = name.strip(), rest.split()
    for item in [name] + deps:
        if not NAME_RE.match(item):
            raise DepgraphError(
                f"line {number}: invalid package name {item!r} "
                "(capital Latin letters expected)"
            )
    return name, list(dict.fromkeys(deps))


def parse_test_repository(text):
    """Разобрать текст описания графа и вернуть :class:`TestRepository`.

    :raises DepgraphError: при синтаксической ошибке или повторе пакета.
    """
    packages = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith(COMMENT_PREFIX):
            continue
        name, deps = _parse_line(line, number)
        if name in packages:
            raise DepgraphError(f"line {number}: duplicate package {name!r}")
        packages[name] = deps
    return TestRepository(packages)


def load_test_repository(path):
    """Прочитать файл тестового репозитория ``path``."""
    try:
        with open(path, encoding="utf-8") as file:
            text = file.read()
    except (OSError, UnicodeDecodeError) as exc:
        raise DepgraphError(f"cannot read test repository: {exc}") \
            from None
    try:
        return parse_test_repository(text)
    except DepgraphError as exc:
        raise DepgraphError(f"{path}: {exc}") from None
