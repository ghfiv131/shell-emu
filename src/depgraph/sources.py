"""Источники рёбер графа: прямые и обратные зависимости."""

from depgraph.repository import load_repository
from depgraph.testrepo import load_test_repository


def open_repository(config):
    """Загрузить репозиторий (реальный или тестовый) и проверить пакет.

    :return: репозиторий с методами ``dependency_names`` и
        ``all_packages``.
    :raises DepgraphError: репозиторий недоступен или пакет не найден.
    """
    if config.test_mode:
        repository = load_test_repository(config.repository)
        repository.check_package(config.package)
        return repository
    repository = load_repository(config.repository)
    repository.find(config.package, config.version)
    return repository


def forward_source(repository, config):
    """Вернуть функцию ``имя -> прямые зависимости``.

    Для корневого пакета реального репозитория используется заданная
    версия, для остальных - версия из индекса.
    """
    if config.test_mode:
        return repository.dependency_names
    root = repository.find(config.package, config.version)

    def get_dependencies(name):
        """Вернуть имена прямых зависимостей пакета ``name``."""
        package = root if name == root.name else repository.find(name)
        deps = repository.direct_dependencies(package)
        return [dep for dep, _ in deps if dep]

    return get_dependencies


def reverse_index(repository):
    """Построить словарь ``пакет -> пакеты, которые от него зависят``."""
    reverse = {}
    for name in repository.all_packages():
        for dep in repository.dependency_names(name):
            reverse.setdefault(dep, []).append(name)
    return reverse


def reverse_source(repository):
    """Вернуть функцию ``имя -> пакеты, напрямую зависящие от него``."""
    reverse = reverse_index(repository)
    return lambda name: sorted(reverse.get(name, []))
