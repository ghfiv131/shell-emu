"""Текстовое представление графа на языке PlantUML и рендеринг в SVG.

SVG получается через HTTP API сервера PlantUML: текст диаграммы
сжимается (deflate), кодируется в base64 с алфавитом PlantUML и
передаётся в URL ``<server>/svg/<код>``. Подойдёт публичный сервер
``https://www.plantuml.com/plantuml`` или локальный
(``docker run -p 8080:8080 plantuml/plantuml-server``).
"""

import base64
import zlib

from depgraph.apkindex import download
from depgraph.errors import DepgraphError

DEFAULT_SERVER = "https://www.plantuml.com/plantuml"
STANDARD_ALPHABET = (b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                     b"0123456789+/")
PLANTUML_ALPHABET = (b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmn"
                     b"opqrstuvwxyz-_")
TRANSLATION = bytes.maketrans(STANDARD_ALPHABET, PLANTUML_ALPHABET)
RAW_DEFLATE = -15
BASE64_GROUP = 3
ROOT_COLOR = "#LightBlue"
CYCLE_COLOR = "#Red"
SVG_PREFIX = b"<svg"
SVG_SEARCH_LIMIT = 512


def _quote(name):
    """Экранировать имя пакета для использования в кавычках PlantUML."""
    return name.replace('"', "'")


def _cycle_edges(graph):
    """Вернуть множество рёбер ``(откуда, куда)``, входящих в циклы."""
    edges = set()
    for cycle in graph.cycles:
        edges.update(zip(cycle, cycle[1:]))
    return edges


def to_plantuml(graph, reverse=False):
    """Сформировать текст диаграммы PlantUML для графа ``graph``.

    Стрелка ``A --> B`` означает «A зависит от B». Для графа обратных
    зависимостей рёбра разворачиваются, чтобы смысл стрелки сохранялся.
    Корневой пакет выделяется цветом, рёбра циклов - красным.
    """
    ids = {name: f"n{index}" for index, name in enumerate(graph.edges)}
    title = "Reverse dependencies" if reverse else "Dependencies"
    lines = ["@startuml", f"title {title} of {_quote(graph.root)}",
             "skinparam defaultTextAlignment center",
             "skinparam rectangle {", "  RoundCorner 10", "}"]
    for name, node in ids.items():
        color = f" {ROOT_COLOR}" if name == graph.root else ""
        lines.append(f'rectangle "{_quote(name)}" as {node}{color}')
    in_cycle = _cycle_edges(graph)
    for source, targets in graph.edges.items():
        for target in targets:
            arrow = f"-[{CYCLE_COLOR}]->" if (source, target) in in_cycle \
                else "-->"
            pair = (target, source) if reverse else (source, target)
            lines.append(f"{ids[pair[0]]} {arrow} {ids[pair[1]]}")
    lines.append("@enduml")
    return "\n".join(lines) + "\n"


def encode(text):
    """Закодировать текст диаграммы для URL сервера PlantUML."""
    compressor = zlib.compressobj(level=9, wbits=RAW_DEFLATE)
    data = compressor.compress(text.encode("utf-8")) + compressor.flush()
    remainder = len(data) % BASE64_GROUP
    if remainder:
        data += b"\0" * (BASE64_GROUP - remainder)
    return base64.b64encode(data).translate(TRANSLATION).decode("ascii")


def render_svg(text, server=DEFAULT_SERVER):
    """Получить SVG-изображение диаграммы от сервера PlantUML.

    :raises DepgraphError: сервер недоступен или вернул не SVG.
    """
    url = f"{server.rstrip('/')}/svg/{encode(text)}"
    svg = download(url, label=f"SVG from PlantUML server {server}")
    if SVG_PREFIX not in svg[:SVG_SEARCH_LIMIT]:
        raise DepgraphError(f"PlantUML server {server} did not return SVG")
    return svg


def save(path, data):
    """Записать ``data`` (str или bytes) в файл ``path``."""
    mode = "wb" if isinstance(data, bytes) else "w"
    encoding = None if isinstance(data, bytes) else "utf-8"
    try:
        with open(path, mode, encoding=encoding) as file:
            file.write(data)
    except OSError as exc:
        raise DepgraphError(f"cannot write {path}: {exc}") from None
