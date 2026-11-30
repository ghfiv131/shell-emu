"""Репозиторий пакетов Alpine Linux: поиск пакетов и их зависимостей."""

from depgraph.apkindex import (dependency_name, download, extract_index,
                               index_url, parse_index)
from depgraph.config import LATEST
from depgraph.errors import DepgraphError


class ApkRepository:
    """Индекс репозитория, загруженный в память."""

    def __init__(self, packages):
        """Построить индексы по списку пакетов ``packages``."""
        self.by_name = {}
        self.providers = {}
        for package in packages:
            self.by_name.setdefault(package.name, []).append(package)
            for token in package.provides:
                name = dependency_name(token)
                self.providers.setdefault(name, []).append(package)

    def find(self, name, version=LATEST):
        """Найти пакет ``name`` версии ``version``.

        :raises DepgraphError: пакет или версия не найдены.
        """
        candidates = self.by_name.get(name)
        if not candidates:
            raise DepgraphError(f"package {name!r} not found in repository")
        if version == LATEST:
            return candidates[-1]
        for package in candidates:
            if package.version == version:
                return package
        available = ", ".join(p.version for p in candidates)
        raise DepgraphError(
            f"package {name!r} version {version!r} not found "
            f"(available: {available})"
        )

    def resolve(self, name):
        """Вернуть имя пакета, удовлетворяющего зависимости ``name``.

        Пакет с таким именем имеет приоритет; иначе выбирается
        поставщик (``p:``) с наибольшим приоритетом ``k:``.
        Возвращает ``None``, если поставщик не найден.
        """
        if name in self.by_name:
            return name
        providers = self.providers.get(name)
        if not providers:
            return None
        return max(providers, key=lambda p: p.priority).name

    def direct_dependencies(self, package):
        """Вернуть прямые зависимости ``package``.

        :return: список пар ``(имя пакета или None, [требования])``
            в порядке первого появления; ``None`` - поставщик не найден.
        """
        result = {}
        for token in package.depends:
            name = dependency_name(token)
            if name is None:
                continue
            resolved = self.resolve(name)
            key = resolved if resolved else f"?{name}"
            result.setdefault(key, (resolved, []))[1].append(token)
        return list(result.values())

    def all_packages(self):
        """Вернуть имена всех пакетов репозитория."""
        return list(self.by_name)

    def dependency_names(self, name):
        """Вернуть имена прямых зависимостей пакета ``name``."""
        deps = self.direct_dependencies(self.find(name))
        return [dep for dep, _ in deps if dep]


def load_repository(url):
    """Скачать и разобрать индекс репозитория по ``url``."""
    packages = parse_index(extract_index(download(index_url(url))))
    if not packages:
        raise DepgraphError(f"repository {url} contains no packages")
    return ApkRepository(packages)
