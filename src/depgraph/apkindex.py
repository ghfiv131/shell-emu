"""Получение и разбор индекса репозитория Alpine Linux (APKINDEX).

Индекс репозитория - архив ``APKINDEX.tar.gz`` в каталоге репозитория.
Файл ``APKINDEX`` внутри архива состоит из записей, разделённых пустой
строкой; каждая строка записи имеет вид ``<буква>:<значение>``:

* ``P`` - имя пакета, ``V`` - версия;
* ``D`` - зависимости через пробел (``libcurl=8.14.1-r2``,
  ``so:libz.so.1``, ``!конфликт``);
* ``p`` - что предоставляет пакет (``so:libcurl.so.4=4.8.0``,
  ``cmd:curl``);
* ``k`` - приоритет поставщика (provider_priority).
"""

import io
import re
import tarfile
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import List

from depgraph.errors import DepgraphError

ARCHIVE_NAME = "APKINDEX.tar.gz"
INDEX_NAME = "APKINDEX"
TIMEOUT_SECONDS = 60
USER_AGENT = "depgraph/0.1 (+python-urllib)"
CONFLICT_PREFIX = "!"
CONSTRAINT_RE = re.compile(r"[<>=~]")
FIELD_SEPARATOR = ":"
FIELD_KEY_LENGTH = 1


@dataclass
class ApkPackage:
    """Запись о пакете из APKINDEX."""

    name: str
    version: str = ""
    depends: List[str] = field(default_factory=list)
    provides: List[str] = field(default_factory=list)
    priority: int = 0


def index_url(repository):
    """Вернуть URL архива индекса для URL репозитория."""
    if repository.endswith(ARCHIVE_NAME):
        return repository
    return f"{repository.rstrip('/')}/{ARCHIVE_NAME}"


def download(url, label=None):
    """Скачать ``url`` и вернуть содержимое (bytes).

    :param label: что показать в сообщении об ошибке вместо ``url``.
    :raises DepgraphError: при сетевой ошибке или ошибке HTTP.
    """
    label = label or url
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request,
                                    timeout=TIMEOUT_SECONDS) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise DepgraphError(f"cannot download {label}: HTTP {exc.code}") \
            from None
    except (urllib.error.URLError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        raise DepgraphError(f"cannot download {label}: {reason}") \
            from None


def extract_index(data):
    """Извлечь текст файла APKINDEX из архива ``data``.

    :raises DepgraphError: если архив повреждён или не содержит индекса.
    """
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            member = tar.extractfile(INDEX_NAME)
            return member.read().decode("utf-8")
    except (tarfile.TarError, KeyError, OSError, EOFError,
            UnicodeDecodeError, AttributeError) as exc:
        raise DepgraphError(f"invalid {ARCHIVE_NAME}: {exc}") from None


def _apply_field(package, key, value):
    """Записать поле ``key`` со значением ``value`` в ``package``."""
    if key == "V":
        package.version = value
    elif key == "D":
        package.depends = value.split()
    elif key == "p":
        package.provides = value.split()
    elif key == "k" and value.isdigit():
        package.priority = int(value)


def parse_record(record):
    """Разобрать одну запись APKINDEX; вернуть ApkPackage или None."""
    fields = {}
    for line in record.splitlines():
        key, sep, value = line.partition(FIELD_SEPARATOR)
        if sep and len(key) == FIELD_KEY_LENGTH:
            fields[key] = value
    if "P" not in fields:
        return None
    package = ApkPackage(fields.pop("P"))
    for key, value in fields.items():
        _apply_field(package, key, value)
    return package


def parse_index(text):
    """Разобрать текст APKINDEX и вернуть список пакетов."""
    records = re.split(r"\n\s*\n", text)
    packages = [parse_record(record) for record in records]
    return [package for package in packages if package is not None]


def dependency_name(token):
    """Вернуть имя из зависимости ``token`` без ограничения версии.

    ``libcurl=8.14.1-r2`` -> ``libcurl``; для конфликтов (``!name``)
    возвращается ``None``.
    """
    if token.startswith(CONFLICT_PREFIX):
        return None
    return CONSTRAINT_RE.split(token, maxsplit=1)[0]
