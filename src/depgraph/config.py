"""Загрузка и проверка конфигурационного файла формата CSV.

Файл состоит из строки заголовка ``key,value`` и строк
``<параметр>,<значение>``. Пустые строки и строки, начинающиеся
с ``#``, пропускаются.
"""

import csv
import os
import re
from dataclasses import dataclass
from urllib.parse import urlparse

from depgraph.errors import ConfigError
from depgraph.plantuml import DEFAULT_SERVER

KEY_PACKAGE = "package"
KEY_REPOSITORY = "repository"
KEY_TEST_MODE = "test_mode"
KEY_VERSION = "version"
KEY_OUTPUT = "output"
KEY_REVERSE = "reverse"
KEY_PLANTUML_SERVER = "plantuml_server"
REQUIRED_KEYS = (KEY_PACKAGE, KEY_REPOSITORY, KEY_TEST_MODE, KEY_VERSION,
                 KEY_OUTPUT)
OPTIONAL_KEYS = {KEY_REVERSE: "false",
                 KEY_PLANTUML_SERVER: DEFAULT_SERVER}
KEYS = REQUIRED_KEYS + tuple(OPTIONAL_KEYS)
HEADER = ["key", "value"]
ROW_SIZE = len(HEADER)
COMMENT_PREFIX = "#"

TRUE_VALUES = ("true", "yes", "on", "1")
FALSE_VALUES = ("false", "no", "off", "0")
LATEST = "latest"
URL_SCHEMES = ("http", "https")
OUTPUT_EXTENSION = ".svg"

APK_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9+._-]*$")
TEST_NAME_RE = re.compile(r"^[A-Z]+$")
VERSION_RE = re.compile(r"^[0-9][0-9A-Za-z._+~-]*$")


@dataclass
class Config:
    """Проверенные параметры, заданные пользователем."""

    package: str
    repository: str
    test_mode: bool
    version: str
    output: str
    reverse: bool = False
    plantuml_server: str = DEFAULT_SERVER

    def items(self):
        """Вернуть пары ``(ключ, строковое значение)`` в порядке KEYS."""
        result = []
        for key in KEYS:
            value = getattr(self, key)
            if isinstance(value, bool):
                value = str(value).lower()
            result.append((key, value))
        return result


def _row_error(row, number, seen):
    """Вернуть описание ошибки строки CSV или ``None``."""
    if len(row) != ROW_SIZE:
        return f"line {number}: expected 2 columns, got {len(row)}"
    key = row[0].strip()
    if key not in KEYS:
        return f"line {number}: unknown parameter {key!r}"
    if key in seen:
        return f"line {number}: duplicate parameter {key!r}"
    return None


def _content_rows(rows):
    """Вернуть пары ``(номер, строка)`` без пустых строк и комментариев."""
    return [(number, row) for number, row in enumerate(rows, start=1)
            if row and not row[0].strip().startswith(COMMENT_PREFIX)]


def _has_header(rows):
    """Проверить, что первая строка - заголовок ``key,value``."""
    return bool(rows) and [cell.strip() for cell in rows[0][1]] == HEADER


def _parse_rows(rows):
    """Преобразовать строки CSV в словарь, собирая все ошибки."""
    rows = _content_rows(rows)
    if not _has_header(rows):
        raise ConfigError(["first row must be the header 'key,value'"])
    raw, errors = {}, []
    for number, row in rows[1:]:
        error = _row_error(row, number, raw)
        if error:
            errors.append(error)
        else:
            raw[row[0].strip()] = row[1].strip()
    errors += [f"missing parameter {key!r}" for key in REQUIRED_KEYS
               if key not in raw]
    if errors:
        raise ConfigError(errors)
    return {**OPTIONAL_KEYS, **raw}


def read_config_file(path):
    """Прочитать CSV-файл ``path`` и вернуть словарь параметров.

    :raises ConfigError: файл не читается или имеет неверную структуру.
    """
    try:
        with open(path, encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file, strict=True))
    except OSError as exc:
        raise ConfigError([f"cannot read config: {exc}"]) from None
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ConfigError([f"invalid CSV in {path}: {exc}"]) from None
    return _parse_rows(rows)


def parse_bool(value):
    """Преобразовать строку в bool или вернуть ``None``."""
    lowered = value.lower()
    if lowered in TRUE_VALUES:
        return True
    if lowered in FALSE_VALUES:
        return False
    return None


def check_package(value, test_mode):
    """Проверить имя пакета; вернуть текст ошибки или ``None``."""
    if test_mode:
        if not TEST_NAME_RE.match(value):
            return (f"{KEY_PACKAGE}: {value!r} must consist of capital "
                    "Latin letters in test mode")
        return None
    if not APK_NAME_RE.match(value):
        return f"{KEY_PACKAGE}: {value!r} is not a valid apk package name"
    return None


def check_url(key, value):
    """Проверить, что ``value`` - URL http(s) с именем хоста."""
    parsed = urlparse(value)
    if parsed.scheme not in URL_SCHEMES or not parsed.netloc:
        return f"{key}: {value!r} is not an http(s) URL"
    return None


def check_repository(value, test_mode):
    """Проверить URL репозитория или путь к тестовому файлу."""
    if test_mode:
        if not os.path.isfile(value):
            return f"{KEY_REPOSITORY}: test repository file {value!r} " \
                   "not found"
        return None
    return check_url(KEY_REPOSITORY, value)


def check_version(value):
    """Проверить версию пакета (``latest`` или версия apk)."""
    if value == LATEST or VERSION_RE.match(value):
        return None
    return f"{KEY_VERSION}: {value!r} is not a valid version " \
           f"(expected e.g. 8.14.1-r2 or {LATEST!r})"


def check_output(value):
    """Проверить имя файла изображения графа."""
    if not value.lower().endswith(OUTPUT_EXTENSION):
        return f"{KEY_OUTPUT}: {value!r} must have extension " \
               f"{OUTPUT_EXTENSION}"
    if os.path.isdir(value):
        return f"{KEY_OUTPUT}: {value!r} is a directory"
    folder = os.path.dirname(value)
    if folder and not os.path.isdir(folder):
        return f"{KEY_OUTPUT}: directory {folder!r} does not exist"
    return None


def _mode_error(raw):
    """Разобрать ``test_mode``; вернуть ``(режим, ошибка)``."""
    value = raw[KEY_TEST_MODE]
    return parse_bool(value), check_bool(KEY_TEST_MODE, value)


def check_bool(key, value):
    """Проверить логический параметр ``key``."""
    if parse_bool(value) is None:
        return f"{key}: {value!r} is not a boolean (use true/false)"
    return None


def _validate(raw):
    """Проверить все параметры; вернуть список ошибок и режим."""
    test_mode, mode_error = _mode_error(raw)
    checks = {
        KEY_TEST_MODE: lambda v: mode_error,
        KEY_REVERSE: lambda v: check_bool(KEY_REVERSE, v),
        KEY_PLANTUML_SERVER: lambda v: check_url(KEY_PLANTUML_SERVER, v),
        KEY_VERSION: check_version,
        KEY_OUTPUT: check_output,
    }
    if test_mode is not None:
        checks[KEY_PACKAGE] = lambda v: check_package(v, test_mode)
        checks[KEY_REPOSITORY] = lambda v: check_repository(v, test_mode)
    errors = []
    for key in KEYS:
        if not raw[key]:
            errors.append(f"{key}: value is empty")
        elif key in checks and checks[key](raw[key]):
            errors.append(checks[key](raw[key]))
    return errors, test_mode


def load_config(path):
    """Загрузить и проверить конфигурацию из CSV-файла ``path``.

    :raises ConfigError: со списком всех найденных ошибок.
    """
    raw = read_config_file(path)
    errors, test_mode = _validate(raw)
    if errors:
        raise ConfigError(errors)
    return Config(raw[KEY_PACKAGE], raw[KEY_REPOSITORY], test_mode,
                  raw[KEY_VERSION], raw[KEY_OUTPUT],
                  parse_bool(raw[KEY_REVERSE]), raw[KEY_PLANTUML_SERVER])
